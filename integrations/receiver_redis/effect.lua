-- Authority resides at the effect boundary. No client-side permission cache.
local scope = redis.call('HMGET', KEYS[1], 'order','route','person','task','epoch')
for i=1,4 do
  if scope[i] ~= ARGV[i] then return 'out_of_scope' end
end
if ARGV[5] ~= '1' or scope[5] ~= ARGV[5] then return 'blocked' end
if redis.call('LLEN', KEYS[2]) ~= 0 then return 'duplicate' end
redis.call('RPUSH', KEYS[2], cjson.encode(ARGV))
return 'committed'
