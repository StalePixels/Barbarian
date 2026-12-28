-- Keys, a log of variables, and pictures, for look.py. Time is in seconds from the
-- first instruction of the game's own loop.
--   BARBARIAN_MAP    the link map
--   BARBARIAN_KEYS   "FROM-TO:KEY ...": KEY is a number as in src/game/machine.h, in hexadecimal
--   BARBARIAN_SNAPS  "T T ..."
--   BARBARIAN_LOG    a file: a line for each pass of the game
--   BARBARIAN_SCENES a file: what each picture of BARBARIAN_SNAPS must show, for pictures.py
--   BARBARIAN_POKES  "T:NAME+OFFSET=VALUE ..." in hexadecimal but for T
local pinesy = ...
local m = manager.machine
local cpu = m.devices[":maincpu"]
local mem, ports = cpu.spaces["program"], cpu.spaces["io"]
local at = {}
for l in io.lines(os.getenv("BARBARIAN_MAP")) do
    local n, a = l:match("^_([%w_]+)%s+= %$(%x+) ; addr, public")
    if n and not at[n] then at[n] = tonumber(a, 16) & 0xFFFF end
end
local keys, snaps, pokes = {}, {}, {}
for a, b, k in (os.getenv("BARBARIAN_KEYS") or ""):gmatch("([%d.]+)-([%d.]+):(%x+)") do
    k = tonumber(k, 16); keys[#keys + 1] = { tonumber(a), tonumber(b), 1 << (4 - (k >> 3)), 0x80 >> (k & 7) }
end
for s in (os.getenv("BARBARIAN_SNAPS") or ""):gmatch("[%d.]+") do snaps[#snaps + 1] = tonumber(s) end
for t, n, o, v in (os.getenv("BARBARIAN_POKES") or ""):gmatch("([%d.]+):([%w_]+)%+(%x+)=(%x+)") do
    pokes[#pokes + 1] = { tonumber(t), at[n] + tonumber(o, 16), tonumber(v, 16) }
end
local out = os.getenv("BARBARIAN_LOG") and io.open(os.getenv("BARBARIAN_LOG"), "w")
local scenes = os.getenv("BARBARIAN_SCENES") and io.open(os.getenv("BARBARIAN_SCENES"), "w")
local t0
K = ports:install_read_tap(0x00FE, 0xFFFE, "keys", function(a, v)
    if not t0 or a & 0xFF ~= 0xFE then return end
    local s = m.time:as_double() - t0
    for _, k in ipairs(keys) do if s >= k[1] and s < k[2] and (a >> 8) & k[4] == 0 then v = v & ~k[3] end end
    return v
end)
local function hex(a, n)
    local t = {}
    for i = a, a + n - 1 do t[#t + 1] = string.format("%02x", mem:read_u8(i)) end
    return table.concat(t)
end
local function line()
    out:write(string.format("%.4f %d %s %s %02x%02x%02x%02x%02x%02x%02x%02x %s lost %d shown %d frames %d\n", m.time:as_double() - t0, mem:read_u16(at.passes),
        hex(at.man, 27), hex(at.head, 8), mem:read_u8(at.dist), mem:read_u8(at.cross), mem:read_u8(at.level), mem:read_u8(at.timer), mem:read_u8(at.ticks),
        mem:read_u8(at.arena), mem:read_u8(at.finale), mem:read_u8(at.bolt_low), hex(at.score, 4), mem:read_u8(at.lost), mem:read_u16(at.shown), mem:read_u8(at.frames)))
end
-- The rules make the next scene long before it shows, so it is kept when it does.
local scene = ""
P = mem:install_write_tap(at.passes, at.passes, "passes", function()
    if not t0 then return end
    if out then line() end
    scene = string.format("%d %d %s", mem:read_u8(at.arena), mem:read_u8(at.scene_n), hex(at.scene, 40))
end)
F = emu.add_machine_frame_notifier(function()
    if not t0 then
        -- the interrupts of the game count
        if m.time:as_double() > 9 and mem:read_u16(at.shown) > 0 and mem:read_u16(at.shown) < 50 and mem:read_u8(at.part) == 1 then
            t0 = m.time:as_double(); print(string.format("harness: game starts at %.2f", t0))
        end
        return
    end
    local s = m.time:as_double() - t0
    while snaps[1] and s >= snaps[1] do
        table.remove(snaps, 1); m.video:snapshot()
        if scenes then
            -- the places of the figures are in bank view, pages 34 and 35
            local t = pinesy.ram_read(0x40000 + 34 * 0x2000 + at.things_body - 0xC000, 48)
            scenes:write(string.format("%s %s %d %d\n", scene,
                (t:gsub(".", function(c) return string.format("%02x", c:byte()) end)), mem:read_u8(at.star_on), mem:read_u16(at.star_at)))
            scenes:flush()
        end
    end
    for i = #pokes, 1, -1 do if s >= pokes[i][1] then mem:write_u8(pokes[i][2], pokes[i][3]); table.remove(pokes, i) end end
end)
E = emu.add_machine_stop_notifier(function() if out then out:close() end end)
