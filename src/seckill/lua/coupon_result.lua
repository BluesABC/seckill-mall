-- 仅可信消费者/恢复任务调用，DB终态提交后才允许镜像/退名额。
-- KEYS[1]账本；ARGV=epoch/userId/requestId/reservationId/state/userCouponId/failureCode。
-- 成功不归还名额；失败按原预占至多归还一次，不删除后来用户占位。
if #KEYS~=1 or #ARGV~=7 then return {'INVALID_ARGUMENT'} end
if ARGV[5]~='SUCCEEDED' and ARGV[5]~='FAILED' then return {'INVALID_ARGUMENT'} end
if redis.call('TYPE',KEYS[1]).ok~='hash' then return {'NOT_READY'} end
if redis.call('HGET',KEYS[1],'epoch')~=ARGV[1] then return {'STALE_EPOCH'} end
local field='req:'..ARGV[3];local raw=redis.call('HGET',KEYS[1],field)
if not raw then return {'NOT_FOUND'} end
local req=cjson.decode(raw)
if req.userId~=ARGV[2] or req.reservationId~=ARGV[4] or req.epoch~=ARGV[1] then return {'RESERVATION_CONFLICT'} end
if req.state~='PROCESSING' then
  if req.state==ARGV[5] and (req.userCouponId or '')==ARGV[6] and (req.failureCode or '')==ARGV[7] then return {'REPLAY',raw} end
  return {'TERMINAL_CONFLICT'}
end
if ARGV[5]=='SUCCEEDED' and #ARGV[6]~=36 then return {'INVALID_ARGUMENT'} end
if ARGV[5]=='FAILED' and (#ARGV[7]<1 or #ARGV[7]>80 or ARGV[6]~='') then return {'INVALID_ARGUMENT'} end
local pending=tonumber(redis.call('HGET',KEYS[1],'pendingCount') or '')
local remaining=tonumber(redis.call('HGET',KEYS[1],'remaining') or '')
if not pending or pending<1 or not remaining or remaining<0 or remaining>100000000 then return {'LEDGER_INCONSISTENT'} end
req.state=ARGV[5]
if ARGV[5]=='FAILED' then
  req.failureCode=ARGV[7];remaining=remaining+1
  if redis.call('HGET',KEYS[1],'user:'..ARGV[2])==ARGV[3] then redis.call('HDEL',KEYS[1],'user:'..ARGV[2]) end
else req.userCouponId=ARGV[6] end
local encoded=cjson.encode(req)
redis.call('HSET',KEYS[1],field,encoded,'remaining',tostring(remaining),'pendingCount',tostring(pending-1))
redis.call('HDEL',KEYS[1],'pending:'..ARGV[4],'sent:'..ARGV[4])
return {'UPDATED',encoded}
