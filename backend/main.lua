-- Backend Lua natif multi-plateforme pour Millennium v3 (Linux, Windows, macOS).
-- Délègue le calcul 100% local au moteur Python (cli_json.py + py_modules/).

local millennium = require("millennium")

local IS_WINDOWS = package.config:sub(1, 1) == "\\"

local function script_dir()
  local info = debug.getinfo(1, "S")
  local source = info and info.source or ""
  local path = source:gsub("^@", "")
  if IS_WINDOWS then
    return path:match("(.*\\)") or ".\\"
  end
  return path:match("(.*/)") or "./"
end

local BACKEND_DIR = script_dir()
local CLI_PATH = BACKEND_DIR .. "cli_json.py"

local function shell_quote(s)
  local str = tostring(s or "")
  if IS_WINDOWS then
    return '"' .. str:gsub('"', '\\"') .. '"'
  end
  return "'" .. str:gsub("'", "'\\''") .. "'"
end

local function escape_json(s)
  return tostring(s or ""):gsub("\\", "\\\\"):gsub('"', '\\"'):gsub("\n", " "):gsub("\r", " ")
end

local function find_python()
  local candidates
  if IS_WINDOWS then
    candidates = { "py -3", "python", "python3" }
  else
    candidates = {
      "/usr/bin/python3",
      "/run/host/usr/bin/python3",
      "/opt/homebrew/bin/python3",
      "/usr/local/bin/python3",
      "python3",
    }
  end
  for _, bin in ipairs(candidates) do
    local probe = IS_WINDOWS
      and (bin .. " --version >nul 2>&1")
      or (shell_quote(bin) .. " --version >/dev/null 2>&1")
    local ok = os.execute(probe)
    if ok == true or ok == 0 then
      return bin
    end
  end
  return IS_WINDOWS and "python" or "python3"
end

local PYTHON_BIN = find_python()

local function run_cli(args)
  local cmd
  if IS_WINDOWS then
    cmd = PYTHON_BIN .. " " .. shell_quote(CLI_PATH) .. " " .. args .. " 2>&1"
  else
    local host_env = "env -u LD_PRELOAD -u LD_LIBRARY_PATH"
    if PYTHON_BIN:sub(1, 10) == "/run/host/" then
      host_env = "env -u LD_PRELOAD LD_LIBRARY_PATH=/run/host/lib/x86_64-linux-gnu:/run/host/usr/lib/x86_64-linux-gnu"
    end
    cmd = host_env .. " " .. shell_quote(PYTHON_BIN) .. " " .. shell_quote(CLI_PATH) .. " " .. args .. " 2>&1"
  end

  local handle = io.popen(cmd, "r")
  if not handle then
    return '{"error":"Unable to start local Python helper."}'
  end
  local output = handle:read("*a") or ""
  handle:close()
  output = output:gsub("^%s+", ""):gsub("%s+$", "")
  if output == "" then
    return '{"error":"Empty response from ' .. escape_json(cmd) .. '"}'
  end
  if output:sub(1, 1) ~= "{" and output:sub(1, 1) ~= "[" then
    return '{"error":"' .. escape_json(output) .. '"}'
  end
  return output
end

function get_hardware()
  return run_cli("get_hardware")
end

function check_game(appid, lang)
  if type(appid) == "table" then
    lang = appid.lang or lang
    appid = appid.appid or appid[1]
  end
  local safe_id = shell_quote(tostring(appid or ""))
  local safe_lang = shell_quote(tostring(lang or "en"))
  return run_cli("check_game " .. safe_id .. " " .. safe_lang)
end

function search_games(query, lang)
  if type(query) == "table" then
    lang = query.lang or lang
    query = query.query or query[1]
  end
  local safe_q = shell_quote(tostring(query or ""))
  local safe_lang = shell_quote(tostring(lang or "en"))
  return run_cli("search_games " .. safe_q .. " " .. safe_lang)
end

local function on_load()
  millennium.ready()
end

local function on_unload()
end

return {
  on_load = on_load,
  on_unload = on_unload,
}
