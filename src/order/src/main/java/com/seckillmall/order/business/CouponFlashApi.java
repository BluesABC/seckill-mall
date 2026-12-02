package com.seckillmall.order.business;

import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.web.bind.annotation.*;

/** 管理员显式发布/停止抢券活动；普通用户无法初始化或重置账本。 */
@RestController
@ConditionalOnProperty(name="mall.business-enabled",havingValue="true")
public class CouponFlashApi {
  private final Sessions sessions;private final CouponFlashCampaigns campaigns;
  public CouponFlashApi(Store store,Sessions sessions,Cache cache,@Value("${mall.lua-directory}") String directory){this.sessions=sessions;this.campaigns=new CouponFlashCampaigns(store,cache,directory);}
  @PostMapping("/api/admin/coupon-campaigns/{id}/flash/{action}")
  public Object control(@PathVariable String id,@PathVariable String action,HttpServletRequest request){
    sessions.auth(request.getHeader("Authorization")).admin();long campaign=Input.id(id);
    return switch(action){case "publish"->campaigns.publish(campaign);case "stop"->campaigns.stop(campaign);default->throw new Fault(404,"NOT_FOUND");};
  }
}
