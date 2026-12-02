-- KEYS[1]单活动账本；ARGV[1]最大字段数（1..10000）。只读原子检查，不执行补偿。
local limit=tonumber(ARGV[1])
if not limit or limit<1 or limit>10000 then return redis.error_reply('INVALID_LIMIT') end
if redis.call('TYPE',KEYS[1]).ok~='hash' then return redis.error_reply('LEDGER_MISSING') end
if redis.call('HLEN',KEYS[1])>limit then return redis.error_reply('AUDIT_SIZE_LIMIT') end
local fields=redis.call('HGETALL',KEYS[1]);local ledger={}
for i=1,#fields,2 do ledger[fields[i]]=fields[i+1] end
local processing,success,pending,invalid=0,0,0,0
local reservations={}
for field,raw in pairs(ledger) do
 if string.sub(field,1,4)=='req:' then
  local ok,req=pcall(cjson.decode,raw)
  if not ok or type(req)~='table' then invalid=invalid+1
  elseif req.state=='PROCESSING' then
   processing=processing+1
   if type(req.reservationId)=='string' then reservations[req.reservationId]=true else invalid=invalid+1 end
  elseif req.state=='SUCCEEDED' then success=success+1
  elseif req.state~='FAILED' then invalid=invalid+1 end
 end
end
for field,_ in pairs(ledger) do
 if string.sub(field,1,8)=='pending:' then
  pending=pending+1
  if not reservations[string.sub(field,9)] then invalid=invalid+1 end
 end
end
local initial=tonumber(ledger.initialCount);local remaining=tonumber(ledger.remaining)
local count=tonumber(ledger.pendingCount)
local passed=initial~=nil and remaining~=nil and count~=nil and remaining>=0 and
 initial==remaining+processing+success and count==processing and pending==processing and invalid==0
local requests={}
if ARGV[2]=='requests' then
 for field,raw in pairs(ledger) do if string.sub(field,1,4)=='req:' then requests[string.sub(field,5)]=raw end end
end
return cjson.encode({requests=requests,passed=passed,initial=initial,remaining=remaining,processing=processing,
 succeeded=success,pendingFields=pending,invalid=invalid,pendingCount=count})
