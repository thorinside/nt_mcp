-- My Standalone UI Script
-- Controls algorithms in the current preset. Unlike Lua Script algorithm
-- callbacks, standalone UI callbacks do not receive a self argument.

local algorithm
local parameter

return {
  name = "My UI Script",
  author = "Your Name",
  description = "Controls one parameter in the current preset",

  init = function()
    algorithm = findAlgorithm("Algorithm Name")
    if algorithm == nil then return "Could not find algorithm" end

    parameter = findParameter(algorithm, "Parameter Name")
    if parameter == nil then return "Could not find parameter" end

    return true
  end,

  pot3Turn = function(value)
    setParameterNormalized(algorithm, parameter, value)
  end,

  encoder1Turn = function(direction)
    local value = getParameter(algorithm, parameter)
    setParameter(algorithm, parameter, value + direction)
  end,

  button2Push = function()
    exit()
  end,

  draw = function()
    drawStandardParameterLine()
    drawText(128, 40, "My UI Script", 15, "centre")
  end
}
