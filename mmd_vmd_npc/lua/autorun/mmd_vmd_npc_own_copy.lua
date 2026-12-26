-- This add-on, in a game where the RTX Remix package left its own copy of it (garrysmod/addons/mmd_vmd_npc).
--
-- The package's copy has the same files, and the game takes a folder add-on's file before a Workshop add-on's. In a
-- start without RTX the package stands down (its ADR 0395): that copy's autorun and tool return at their first line
-- when NativeLoaderRTXStart() says no. The subscribed add-on never ran then either: "Unknown command: +mmd_wheel", no
-- tool, no dance (a player's report of 2026-12-24).
--
-- This file has a name the package does not have, and runs after mmd_vmd_npc.lua. When that one stood down, those two
-- files alone are told that RTX started, and the autorun runs again. The rest of the package still stands down.
local rtx_started = NativeLoaderRTXStart
if not isfunction(rtx_started) or rtx_started() then return end
if MMDVMDNPC and MMDVMDNPC.L then return end

local OURS = { "lua/autorun/mmd_vmd_npc.lua", "gmod_tool/stools/mmd_vmd_npc.lua" }

NativeLoaderRTXStart = function(...)
    local caller = debug.getinfo(2, "S")
    local source = string.gsub(tostring(caller and caller.source or ""), "\\", "/")
    for _, file in ipairs(OURS) do
        if string.sub(source, -#file) == file then return true end
    end
    return rtx_started(...)
end

include("autorun/mmd_vmd_npc.lua")
