-- Runs a part of the original in a 48K Spectrum in MAME, from the bytes of the
-- tape, and writes the state of each pass of the main loop.
--   BARBARIAN_TAP    the tape          BARBARIAN_LOG     the file to write
--   BARBARIAN_PART   1 or 2            BARBARIAN_PASSES  how many passes
--   BARBARIAN_SETUP  "CTL1 CTL2 TIMER LEVEL SEED", in hexadecimal
--   BARBARIAN_KEYS   "PASS:IN1,IN2 ...": what is held from this pass on, as bits
--                    fire, up, down, left, right. PASS is decimal
--   BARBARIAN_POKES  "PASS:ADDRESS=VALUE ..." before the pass
-- Control 5 is Kempston for player 1, control 2 the keys 6 to 0 for player 2. The
-- menu, the tune and the R register are patched out.
local m = manager.machine
local cpu = m.devices[":maincpu"]
local mem, ports = cpu.spaces["program"], cpu.spaces["io"]
local f = assert(io.open(os.getenv("BARBARIAN_TAP"), "rb"))
local tape = f:read("a"); f:close()
local out = assert(io.open(os.getenv("BARBARIAN_LOG"), "w"))
local part, PASSES = tonumber(os.getenv("BARBARIAN_PART")), tonumber(os.getenv("BARBARIAN_PASSES"))
local sh = part == 2 and 0x36 or 0
local setup, keys, pokes = {}, {}, {}
for v in os.getenv("BARBARIAN_SETUP"):gmatch("%x+") do setup[#setup + 1] = tonumber(v, 16) end
for p, a, b in (os.getenv("BARBARIAN_KEYS") or ""):gmatch("(%d+):(%x+),(%x+)") do keys[tonumber(p)] = { tonumber(a, 16), tonumber(b, 16) } end
for p, a, v in (os.getenv("BARBARIAN_POKES") or ""):gmatch("(%d+):(%x+)=(%x+)") do
    p = tonumber(p); pokes[p] = pokes[p] or {}; table.insert(pokes[p], { tonumber(a, 16), tonumber(v, 16) })
end
local pass, down, seed, over = 0, { 0, 0 }, setup[5], false
local function begin(p)
    down = keys[p] or down
    for _, k in ipairs(pokes[p] or {}) do mem:write_u8(k[1] >= 0xB69B and k[1] - sh or k[1], k[2]) end
end
local function hex(a, n)
    local t = {}
    for i = a, a + n - 1 do t[#t + 1] = string.format("%02x", mem:read_u8(i)) end
    return table.concat(t)
end
local function finish(why)
    if over then return end
    over = true; out:write(why, "\n"); out:close(); m:exit()
end
local function start()
    for i = 0, 0xBFFF do mem:write_u8(0x4000 + i, tape:byte(7247 + i)) end
    -- the flip table and the tables of the start of the program, then the fight
    local stop = part == 1 and 0x89AF or 0x89AF
    local think = part == 1 and 0x8BD9 or 0x8BD4
    for i, b in ipairs({ 0x3A, 0x00, 0x5C, 0x00 }) do mem:write_u8(think + i - 1, b) end      -- LD A,(5C00) for LD A,R and AND 1F
    mem:write_u8(0x8430, 0xC9)
    mem:write_u8(part == 1 and 0x9940 or 0x99CB, setup[1] == 0x80 and 0xC8 or 0)
    mem:write_u8(stop, 0xC3); mem:write_u8(stop + 1, 0xDB); mem:write_u8(stop + 2, 0x89)     -- JP 89DB
    M = mem:install_write_tap(part == 1 and 0xBA0E or 0xB9D8, part == 1 and 0xBA0E or 0xB9D8, "menu", function()
        if (cpu.state["PC"].value & 0xFFF0) == 0x8A40 then finish("MENU") end
    end)
    R = mem:install_read_tap(0x5C00, 0x5C00, "random", function()
        seed = (seed * 75 + 74) % 65537
        return seed & 31
    end)
    J = ports:install_read_tap(0x0000, 0xFFFF, "stick", function(a) if a & 0xFF == 0x1F then return down[1] end end)
    K = ports:install_read_tap(0x00FE, 0xFFFE, "keys", function(a, v)
        if a & 0xFF ~= 0xFE then return end
        v = v | 0x1F
        if a & 0x1000 == 0 then
            local k = down[2]
            v = v & ~((k >> 4 & 1) | (k >> 2 & 2) | (k & 4) | (k << 3 & 16) | (k << 3 & 8))
        end
        return v
    end)
    H = mem:install_write_tap(0xB9A9 - sh, 0xB9A9 - sh, "pass", function(_, v)
        if over or v == 2 or cpu.state["PC"].value > 0x9D80 or not begun then return end
        -- the second write of a pair, with 0, is after one with 2
        out:write(string.format("%d %.7f %s %s %s %s %s\n", pass, m.time:as_double(), hex(0xB559, 27), hex(0xB70F - sh, 8),
            hex(0xB728 - sh, 1) .. hex(0xBA0D - sh, 1) .. hex(0xB9FC - sh, 1) .. hex(0xB70E - sh, 1) .. hex(0xB9A8 - sh, 1) .. hex(0xB576, 1)
            .. hex(0xBA0E - sh, 1) .. hex(0xB75D - sh, 1), hex(0xB97B - sh, 4), hex(0xB719 - sh, 2)))
        pass = pass + 1
        if pass > PASSES then finish("END") return end
        begin(pass)
    end)
    -- from the entry of the program: its tables, then the loop
    mem:write_u8(0xB9FC - sh, setup[4])
    cpu.state["IFF1"].value = 0
    cpu.state["SP"].value = 0xFFF0
    cpu.state["PC"].value = 0x89A8
    G = mem:install_write_tap(0xB9A8 - sh, 0xB9A8 - sh, "begin", function()
        if begun then return end
        begun = true
        mem:write_u8(0xB559, setup[1]); mem:write_u8(0xB562, setup[2])
        mem:write_u8(0xB70E - sh, setup[3])
        begin(0)
    end)
end
local n = 0
F = emu.add_machine_frame_notifier(function() n = n + 1; if n == 100 then start() end end)
