local state = redis.call('HMGET', KEYS[1], 'order','epoch')
if state[1] ~= ARGV[1] or ARGV[2] ~= '2' or ARGV[3] ~= 'stop'
  or (state[2] ~= '1' and state[2] ~= '2') then return {} end
redis.call('HSET', KEYS[1], 'epoch', '2')
return {state[1], '2', 'stop'}
