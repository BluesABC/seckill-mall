-- relay发送租期：KEYS[1]账本，ARGV=reservationId/epoch/leaseMs。
-- 发送前原子占短租，进程崩溃只延迟重投，不删除事件；消费终态才清除pending。
if #KEYS~=1 or #ARGV~=3 then return {'INVALID_ARGUMENT'} end
if redis.call('TYPE',KEYS[1]).ok~='hash' then return {'NOT_READY'} end
if redis.call('HGET',KEYS[1],'epoch')~=ARGV[2] then return {'STALE_EPOCH'} end
local raw=redis.call('HGET',KEYS[1],'pending:'..ARGV[1])
if not raw then return {'FINISHED'} end
local lease=tonumber(ARGV[3]);if not lease or lease<1000 or lease>60000 then return {'INVALID_ARGUMENT'} end
local clock=redis.call('TIME');local now=tonumber(clock[1])*1000+math.floor(tonumber(clock[2])/1000)
local untilMs=tonumber(redis.call('HGET',KEYS[1],'sent:'..ARGV[1]) or '0')
if not untilMs then return {'LEDGER_INCONSISTENT'} end
if untilMs>now then return {'WAIT'} end
redis.call('HSET',KEYS[1],'sent:'..ARGV[1],tostring(now+lease))
return {'SEND',raw}
