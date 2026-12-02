-- KEYS[1]优惠券账本；ARGV=campaignId/ruleVersion/epoch/startMs/endMs/initialCount。
-- 仅可信后台初始化PREPARING，重复执行不覆盖remaining/用户/待投递记录。
if #KEYS~=1 or #ARGV~=6 then return {'INVALID_ARGUMENT'} end
local first=tonumber(ARGV[4]);local last=tonumber(ARGV[5]);local count=tonumber(ARGV[6])
if not first or not last or last<=first or not count or count<0 or count>100000000 or count~=math.floor(count) then return {'INVALID_ARGUMENT'} end
local kind=redis.call('TYPE',KEYS[1]).ok
if kind~='none' then
  if kind~='hash' then return {'LEDGER_CONFLICT'} end
  local existing=redis.call('HMGET',KEYS[1],'campaignId','ruleVersion','epoch','startMs','endMs','initialCount')
  for i=1,6 do if existing[i]~=ARGV[i] then return {'LEDGER_CONFLICT'} end end
  return {'REPLAY'}
end
redis.call('HSET',KEYS[1],'state','PREPARING','campaignId',ARGV[1],'ruleVersion',ARGV[2],'epoch',ARGV[3],'startMs',ARGV[4],'endMs',ARGV[5],'initialCount',ARGV[6],'remaining',ARGV[6],'pendingCount','0')
return {'INITIALIZED'}
