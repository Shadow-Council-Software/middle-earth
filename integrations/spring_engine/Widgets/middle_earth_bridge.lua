-- MIDDLE-EARTH prototype bridge for Spring-engine games (BAR, Zero-K, etc.).
-- Copy into your game's "Widgets" folder and enable in-game.
--
-- Requires LuaSocket (enabled by default on many Spring builds; see
-- https://springrts.com/wiki/Lua_Socket ).
--
-- Configure host/port/team below, then in-game:
--   F8  -> PING_MAP at grid (10,10)
--   F9  -> MOVE_TO grid (12,8)
--
-- Protocol: JSON one line per message (docs/protocol-v1.md).

function widget:GetInfo()
  return {
    name    = "Middle-Earth Bridge",
    desc    = "TCP bridge to MIDDLE-EARTH (RTS slot); F8 ping / F9 move demo",
    author  = "middle-earth",
    date    = "2026-04-11",
    license = "MIT",
    layer   = 0,
    enabled = false,
  }
end

local socket = require("socket")

local cfg = {
  host = "127.0.0.1",
  port = 8765,
  team = "alpha", -- middle-earth: alpha|beta
}

local client
local rxbuf = ""
local joined = false

local function send_raw(line)
  if client == nil then
    return
  end
  local ok, err = client:send(line .. "\n")
  if not ok then
    Spring.Echo("[ME] send failed: " .. tostring(err))
  end
end

local function try_join()
  if joined or client == nil then
    return
  end
  local pid = (Spring.GetMyPlayerID and Spring.GetMyPlayerID()) or 0
  send_raw(
    string.format(
      '{"type":"join","client_id":"spring-p%d","role":"RTS","team":"%s"}',
      pid,
      cfg.team
    )
  )
  joined = true
  Spring.Echo("[ME] join sent as RTS team=" .. cfg.team)
end

local function pump_recv()
  if client == nil then
    return
  end
  client:settimeout(0)
  local chunk, err, partial = client:receive(4096)
  if partial and partial ~= "" then
    rxbuf = rxbuf .. partial
  end
  if chunk and chunk ~= "" then
    rxbuf = rxbuf .. chunk
  end
  while true do
    local nl = rxbuf:find("\n")
    if not nl then
      break
    end
    local line = rxbuf:sub(1, nl - 1)
    rxbuf = rxbuf:sub(nl + 1)
    if line ~= "" then
      Spring.Echo("[ME] << " .. line)
    end
  end
end

function widget:Initialize()
  client = socket.tcp()
  client:settimeout(3)
  local ok, err = client:connect(cfg.host, cfg.port)
  if not ok then
    Spring.Echo("[ME] connect failed: " .. tostring(err))
    client:close()
    client = nil
    return
  end
  client:settimeout(0)
  Spring.Echo("[ME] connected to " .. cfg.host .. ":" .. tostring(cfg.port))
  try_join()
end

function widget:Shutdown()
  if client ~= nil then
    client:close()
    client = nil
  end
end

function widget:GameFrame(n)
  if client == nil then
    return
  end
  pump_recv()
  if not joined and (n % 90 == 0) then
    try_join()
  end
end

function widget:KeyPress(key, mods, isRepeat)
  if isRepeat then
    return false
  end
  if client == nil then
    return false
  end
  -- F8 / F9 (typical SDL keycodes; adjust if your build differs)
  if key == 289 then
    send_raw('{"type":"action","action_type":"PING_MAP","payload":{"point":[10,10]}}')
    Spring.Echo("[ME] PING_MAP sent")
    return true
  end
  if key == 290 then
    send_raw('{"type":"action","action_type":"MOVE_TO","payload":{"target":[12,8]}}')
    Spring.Echo("[ME] MOVE_TO sent")
    return true
  end
  return false
end
