const { app, BrowserWindow, dialog, shell } = require("electron");
const { spawn } = require("node:child_process");
const { existsSync, readFileSync } = require("node:fs");
const path = require("node:path");

const projectRoot = path.resolve(__dirname, "../..");
const startupTimeoutMs = 45_000;
let backendProcess;
let backendStartedHere = false;
let mainWindow;

function readEnvValue(name, fallback) {
  const envFile = path.join(projectRoot, ".env");
  if (!existsSync(envFile)) return fallback;

  const line = readFileSync(envFile, "utf8")
    .split(/\r?\n/)
    .find((entry) => entry.trim().startsWith(`${name}=`));
  if (!line) return fallback;

  const value = line.slice(line.indexOf("=") + 1).trim();
  return value.replace(/^(['"])(.*)\1$/, "$2");
}

function getServerUrl() {
  const host = readEnvValue("SERVER_HOST", "localhost").toLowerCase();
  const port = Number(readEnvValue("SERVER_PORT", "5030"));
  if (!["localhost", "127.0.0.1", "::1"].includes(host)) {
    throw new Error("The desktop app only supports a localhost server address.");
  }
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error("SERVER_PORT in .env must be a valid TCP port.");
  }

  const urlHost = host.includes(":") ? `[${host}]` : host;
  return `http://${urlHost}:${port}`;
}

async function isAppServerReady(serverUrl) {
  try {
    const response = await fetch(serverUrl, {
      signal: AbortSignal.timeout(1_000),
    });
    if (!response.ok || !response.headers.get("content-type")?.includes("text/html")) {
      return false;
    }
    return (await response.text()).includes("<title>DHARMA");
  } catch {
    return false;
  }
}

function startBackend(serverUrl) {
  const python = path.join(
    projectRoot,
    ".venv",
    process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
  );
  const command = existsSync(python) ? python : "uv";
  const args = existsSync(python)
    ? ["server.py"]
    : ["run", "--project", projectRoot, "python", "server.py"];
  const output = [];

  backendProcess = spawn(command, args, {
    cwd: projectRoot,
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true,
  });
  backendStartedHere = true;

  for (const stream of [backendProcess.stdout, backendProcess.stderr]) {
    stream.setEncoding("utf8");
    stream.on("data", (chunk) => {
      output.push(chunk);
      if (output.join("").length > 12_000) output.shift();
      process.stdout.write(chunk);
    });
  }

  return new Promise((resolve, reject) => {
    let startupError;
    backendProcess.once("error", (error) => {
      startupError = error;
    });

    const startedAt = Date.now();
    const poll = async () => {
      if (await isAppServerReady(serverUrl)) {
        resolve();
        return;
      }
      if (startupError || backendProcess.exitCode !== null) {
        reject(
          new Error(
            `The booking server could not start. Check that uv and the project dependencies are installed.\n${startupError?.message || output.join("")}`,
          ),
        );
        return;
      }
      if (Date.now() - startedAt >= startupTimeoutMs) {
        reject(
          new Error(
            `The booking server did not become ready in time.\n${output.join("")}`,
          ),
        );
        return;
      }
      setTimeout(poll, 350);
    };

    void poll();
  });
}

async function ensureBackend(serverUrl) {
  if (await isAppServerReady(serverUrl)) return;
  await startBackend(serverUrl);
}

function stopBackend() {
  if (
    backendStartedHere &&
    backendProcess &&
    backendProcess.exitCode === null &&
    backendProcess.signalCode === null
  ) {
    backendProcess.kill("SIGTERM");
  }
}

function createWindow(serverUrl) {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 860,
    minWidth: 800,
    minHeight: 600,
    frame: true,
    title: "DHARMA · Agenda de producción",
    show: false,
    backgroundColor: "#f2efe7",
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  const allowedOrigin = new URL(serverUrl).origin;
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("https://") || url.startsWith("http://")) {
      void shell.openExternal(url);
    }
    return { action: "deny" };
  });
  mainWindow.webContents.on("will-navigate", (event, url) => {
    if (new URL(url).origin !== allowedOrigin) {
      event.preventDefault();
      if (url.startsWith("https://") || url.startsWith("http://")) {
        void shell.openExternal(url);
      }
    }
  });

  mainWindow.once("ready-to-show", () => mainWindow.show());
  mainWindow.on("closed", () => {
    mainWindow = undefined;
  });
  void mainWindow.loadURL(serverUrl);
}

const hasSingleInstanceLock = app.requestSingleInstanceLock();
if (!hasSingleInstanceLock) {
  app.quit();
} else {
  app.on("second-instance", () => {
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });

  app.whenReady().then(async () => {
    try {
      const serverUrl = getServerUrl();
      await ensureBackend(serverUrl);
      createWindow(serverUrl);
    } catch (error) {
      stopBackend();
      dialog.showErrorBox(
        "Room Assistant could not start",
        error instanceof Error ? error.message : String(error),
      );
      app.quit();
    }
  });

  app.on("before-quit", stopBackend);
  app.on("window-all-closed", () => app.quit());
  process.on("exit", stopBackend);
}
