-- The time of each change of the speaker, in T-states of 3.5 MHz, for sounds.py.
--   BARBARIAN_SPEAKER   the file to write
--   BARBARIAN_ORIGINAL  the tape of the original: then this is a 48K Spectrum, which
--                       runs it from its start. Without it, look.lua runs the Next
--   BARBARIAN_PRESS     for the original: "FROM-TO:ROW,MASK ..." in seconds
local m = manager.machine
local cpu = m.devices[":maincpu"]
local mem, ports = cpu.spaces["program"], cpu.spaces["io"]
local log, on = assert(io.open(os.getenv("BARBARIAN_SPEAKER"), "w")), 0
SPEAKER = ports:install_write_tap(0x0000, 0xFFFF, "speaker", function(a, v)
    if a & 1 == 0 and v & 16 ~= on then
        on = v & 16
        log:write(m.time:as_ticks(3500000), " ", on, "\n")
    end
end)
local tape = os.getenv("BARBARIAN_ORIGINAL")
if tape then
    local f = assert(io.open(tape, "rb")); local t = f:read("a"); f:close()
    local n, t0 = 0, nil
    local press = {}
    for a, b, r, k in (os.getenv("BARBARIAN_PRESS") or ""):gmatch("([%d.]+)-([%d.]+):(%x+),(%x+)") do
        press[#press + 1] = { tonumber(a), tonumber(b), tonumber(r, 16), tonumber(k, 16) }
    end
    PRESS = ports:install_read_tap(0x0000, 0xFFFF, "keys", function(a, v)
        if not t0 or a & 0xFF ~= 0xFE then return end
        local s = m.time:as_double() - t0
        v = v | 0x1F
        for _, k in ipairs(press) do if s >= k[1] and s < k[2] and (a >> 8) & k[3] == 0 then v = v & ~k[4] end end
        return v
    end)
    FRAME = emu.add_machine_frame_notifier(function()
        n = n + 1
        if n == 110 then
            for i = 0, 0xBFFF do mem:write_u8(0x4000 + i, t:byte(7247 + i)) end
            cpu.state["IFF1"].value = 0; cpu.state["SP"].value = 0xFFFE; cpu.state["PC"].value = 0x89A8
            t0 = m.time:as_double()
        end
    end)
else
    dofile(os.getenv("BARBARIAN_LOOK"))
end
