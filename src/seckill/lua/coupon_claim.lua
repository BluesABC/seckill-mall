-- 优惠券预占：KEYS[1]活动账本Hash；ARGV=userId/requestId/reservationId/epoch。
-- 初始化字段：state/campaignId/ruleVersion/epoch/startMs/endMs/remaining/pendingCount。
-- 同Hash原子登记req/user/pending，Redis TIME统一窗口；不设置提前删除幂等记录的TTL。
-- 返回ACCEPTED/REPLAY/ALREADY_CLAIMED及原请求JSON，或稳定错误码；ACCEPTED不是到账。
if #KEYS~=1 or (#ARGV~=4 and #ARGV~=5) then return {'INVALID_ARGUMENT'} end
if not string.match(ARGV[1],'^[1-9]%d*$') or #ARGV[1]>19 or #ARGV[2]~=36 or #ARGV[3]~=36 then return {'INVALID_ARGUMENT'} end
if redis.call('TYPE',KEYS[1]).ok~='hash' then return {'NOT_READY'} end
local meta=redis.call('HMGET',KEYS[1],'state','campaignId','ruleVersion','epoch','startMs','endMs','remaining','pendingCount')
if not meta[1] or not meta[2] or not meta[3] or not meta[4] then return {'NOT_READY'} end
if meta[4]~=ARGV[4] then return {'STALE_EPOCH'} end
local raw=redis.call('HGET',KEYS[1],'req:'..ARGV[2])
if raw then
  local req=cjson.decode(raw)
  if req.userId~=ARGV[1] then return {'REQUEST_CONFLICT'} end
  return {'REPLAY',raw}
end
local prior=redis.call('HGET',KEYS[1],'user:'..ARGV[1])
if prior then
  local original=redis.call('HGET',KEYS[1],'req:'..prior)
  if not original then return {'LEDGER_INCONSISTENT'} end
  return {'ALREADY_CLAIMED',original}
end
local startMs=tonumber(meta[5]);local endMs=tonumber(meta[6]);local remaining=tonumber(meta[7]);local pending=tonumber(meta[8])
if not startMs or not endMs or not remaining or not pending or remaining<0 or remaining>100000000 or pending<0 or pending>100000000 then return {'NOT_READY'} end
if remaining~=math.floor(remaining) or pending~=math.floor(pending) or endMs<=startMs then return {'NOT_READY'} end
if meta[1]~='ACTIVE' then return {'CAMPAIGN_NOT_ACTIVE'} end
local clock=redis.call('TIME');local now=tonumber(clock[1])*1000+math.floor(tonumber(clock[2])/1000)
if now<startMs or now>=endMs then return {'CLAIM_WINDOW_CLOSED'} end
if remaining<1 then return {'SOLD_OUT'} end
local maximum=tonumber(ARGV[5] or '1000')
if not maximum or maximum<1 or maximum~=math.floor(maximum) then return {'INVALID_ARGUMENT'} end
if pending>=maximum then return {'BACKPRESSURE'} end
if redis.call('HEXISTS',KEYS[1],'pending:'..ARGV[3])==1 then return {'RESERVATION_CONFLICT'} end
local event={schemaVersion=1,eventType='COUPON_RESERVED',eventId=ARGV[3],requestId=ARGV[2],reservationId=ARGV[3],userId=ARGV[1],campaignId=meta[2],ruleVersion=meta[3],epoch=meta[4],createdAtMs=tostring(now)}
local request={requestId=ARGV[2],reservationId=ARGV[3],userId=ARGV[1],campaignId=meta[2],epoch=meta[4],state='PROCESSING',createdAtMs=tostring(now)}
local encoded=cjson.encode(request)
redis.call('HSET',KEYS[1],'remaining',tostring(remaining-1),'pendingCount',tostring(pending+1),'user:'..ARGV[1],ARGV[2],'req:'..ARGV[2],encoded,'pending:'..ARGV[3],cjson.encode(event))
return {'ACCEPTED',encoded}
