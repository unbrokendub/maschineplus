-- Test the actual assembled renderer, including the generated word index.
local root=(...) or "state/release/"
local file=assert(io.open(root.."Scripts/Maschine/MaschineStudio/MaschineStudioController.lua"))
local controller=file:read("a")
file:close()
return assert(controller:match("local UD816 = {}.-\nend\n"),"Missing UD816 renderer")
