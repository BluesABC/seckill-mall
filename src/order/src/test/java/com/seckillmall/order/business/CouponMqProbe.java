package com.seckillmall.order.business;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.seckillmall.order.messaging.RocketMessageReceiver;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import org.springframework.data.redis.connection.lettuce.LettuceConnectionFactory;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.*;
import org.springframework.transaction.support.TransactionTemplate;

/** 独立Topic真实Broker消费；外部编排实际C++ relay，提交数据库后才ACK。 */
public final class CouponMqProbe {
  private static void check(boolean v,String reason){if(!v)throw new AssertionError(reason);}
  public static void main(String[] args)throws Exception{
    String database=System.getenv("COUPON_TEST_DATABASE"),prefix=System.getenv("MALL_KEY_PREFIX");
    if(database==null||!database.matches("coupon_test_[a-f0-9]{16}")||prefix==null||!prefix.startsWith("couponmq_"))throw new IllegalArgumentException("ISOLATED_TEST_REQUIRED");
    var json=new ObjectMapper();
    var ds=new DriverManagerDataSource("jdbc:mysql://seckill-mall-support-lab-mysql-1:3306/"+database+"?allowPublicKeyRetrieval=true&useSSL=false","root",System.getenv("COUPON_TEST_PASSWORD"));
    var store=new Store(new JdbcTemplate(ds),new TransactionTemplate(new DataSourceTransactionManager(ds)));
    var factory=new LettuceConnectionFactory("seckill-mall-support-lab-redis-1",6379);factory.afterPropertiesSet();factory.start();
    try(var receiver=new RocketMessageReceiver(System.getenv("MALL_MQ_ENDPOINT"),System.getenv("MALL_MQ_TOPIC"),System.getenv("COUPON_TEST_GROUP"))){
      var redis=new StringRedisTemplate(factory);var cache=new Cache(redis,json,prefix,"/app/lua");long now=store.now();
      long template=store.insert("INSERT INTO coupon_templates(title,kind,threshold_fen,face_fen,scope_kind,valid_from_ms,valid_until_ms,created_by,created_at_ms) VALUES('mq fixture','AMOUNT',0,100,'ALL',?,?,1,?)",now-1000,now+3600000,now);
      long campaign=store.insert("INSERT INTO coupon_campaigns(template_id,mode,total_count,claim_from_ms,claim_until_ms,created_by,created_at_ms) VALUES(?,'FLASH',1,?,?,1,?)",template,now-1000,now+3600000,now);
      var published=new CouponFlashCampaigns(store,cache,"/app/lua").publish(campaign);
      String ledger=prefix+":coupon:{"+campaign+"}:ledger";
      var reserved=cache.eval(Files.readString(Path.of("/app/lua/coupon_claim.lua")),ledger,"1",UUID.randomUUID().toString(),UUID.randomUUID().toString(),published.get("epoch").toString(),"100");
      check("ACCEPTED".equals(reserved.getFirst()),"PREOCCUPIED");
      System.out.println("COUPON_MQ_READY");System.out.flush();
      long deadline=System.nanoTime()+Duration.ofSeconds(120).toNanos();
      String committedReservation=null;
      while(System.nanoTime()<deadline){
        for(var message:receiver.receive(1,Duration.ofSeconds(30))){
          var event=CouponReservedEvent.parse(json.readTree(RocketMessageReceiver.body(message)));
          check(event.campaignId()==campaign&&event.userId()==1,"MESSAGE_IDENTITY");
          var consumer=new CouponFlashConsumer(store,cache);var result=consumer.accept(event);
          check("SUCCEEDED".equals(result.get("state")),"MYSQL_ISSUED");
          if(committedReservation==null){
            // 实际模拟提交成功但ACK丢失：不确认首条，等待Broker不可见租约到期重投。
            committedReservation=event.reservationId();
            System.out.println("COUPON_MQ_COMMITTED_WITHOUT_ACK");System.out.flush();continue;
          }
          check(committedReservation.equals(event.reservationId()),"BROKER_REDELIVERY_IDENTITY");
          check(result.get("user_coupon_id").equals(consumer.accept(event).get("user_coupon_id")),"CONSUMER_IDEMPOTENCY");
          receiver.ack(message);
          new CouponFlashMirror(store,cache).drain();
          check("0".equals(redis.opsForHash().get(ledger,"pendingCount")),"PENDING_CLEARED");
          check("0".equals(redis.opsForHash().get(ledger,"remaining")),"NO_FALSE_RESTOCK");
          check(store.db.queryForObject("SELECT COUNT(*) FROM user_coupons WHERE campaign_id=?",Integer.class,campaign)==1,"EXACTLY_ONE_COUPON");
          System.out.println("COUPON_MQ_RESULT="+json.writeValueAsString(Map.of("passed",true,"campaignId",Long.toString(campaign),"cppRelay",true,"realBroker",true,"mysqlCouponCount",1,"pendingCleared",true,"consumerReplay",true,"ackLossRedelivery",true,"scope","Lua reservation -> C++ relay -> RocketMQ -> Java commit without ACK -> Broker redelivery -> Redis result; excludes C++ HTTP admission")));
          return;
        }
      }
      throw new AssertionError("BROKER_DELIVERY_TIMEOUT");
    }finally{factory.destroy();}
  }
}
