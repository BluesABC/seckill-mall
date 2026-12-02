-- KEYS[1]账本；ARGV=epoch/目标状态。后台确认DB发布后激活，停止不释放预占。
if #KEYS~=1 or #ARGV~=2 then return {'INVALID_ARGUMENT'} end
if redis.call('TYPE',KEYS[1]).ok~='hash' then return {'NOT_READY'} end
if redis.call('HGET',KEYS[1],'epoch')~=ARGV[1] then return {'STALE_EPOCH'} end
local target=ARGV[2];local state=redis.call('HGET',KEYS[1],'state')
if target~='ACTIVE' and target~='STOPPED' then return {'INVALID_ARGUMENT'} end
if state==target then return {'REPLAY'} end
if target=='ACTIVE' and state~='PREPARING' then return {'STATE_CONFLICT'} end
redis.call('HSET',KEYS[1],'state',target)
return {'UPDATED'}
