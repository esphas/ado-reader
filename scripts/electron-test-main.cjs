// Test-only entry point: never use the real profile or register OS protocols.
const path = require("path");
const { app, session } = require("electron");
if (!process.env.ADO_TEST_PROFILE) throw new Error("ADO_TEST_PROFILE is required");
app.setPath("appData", path.resolve(process.env.ADO_TEST_PROFILE));
app.setAsDefaultProtocolClient = () => false;
require.cache[require.resolve("electron-is-dev")] = { exports: false };
global.adoTestRequests = [];
global.adoTestPrepareBackup = async () => {
  const fs = require("fs");
  const Database = require("better-sqlite3");
  const { dialog } = require("electron");
  const { backupToPath } = require("../src/utils/main/backup-util");
  const source = path.join(process.env.ADO_TEST_PROFILE, "original-library");
  fs.mkdirSync(path.join(source, "config"), { recursive: true });
  fs.mkdirSync(path.join(source, "book"), { recursive: true });
  fs.writeFileSync(path.join(source, "book", "migration.txt"), "Migration fixture book.");
  const books = new Database(path.join(source, "config", "books.db"));
  books.exec("CREATE TABLE books (key text PRIMARY KEY, name text, author text, description text, md5 text, cover text, format text, publisher text, size integer, page integer, path text, charset text)");
  books.prepare("INSERT INTO books VALUES (?,?,?,?,?,?,?,?,?,?,?,?)").run("migration", "Migration fixture", "Author", "", "fixture", "", "TXT", "", 23, 1, "", "utf-8");
  books.close();
  const notes = new Database(path.join(source, "config", "notes.db"));
  notes.exec("CREATE TABLE notes (key text PRIMARY KEY, bookKey text, date text, chapter text, chapterIndex integer, text text, cfi text, range text, notes text, percentage text, color integer, tag text)");
  notes.prepare("INSERT INTO notes VALUES (?,?,?,?,?,?,?,?,?,?,?,?)").run("note", "migration", '{"year":2026,"month":12,"day":3}', "Chapter", 0, "Quote", "", "", "Preserved note", "0.2", 0, "[]");
  notes.close();
  fs.writeFileSync(path.join(source, "config", "config.json"), JSON.stringify({
    storageLocation: source,
    allowScriptBooks: JSON.stringify(["migration"]),
    readerConfig: JSON.stringify({ lang: "en", fontSize: "24", isEnableKoodoSync: "yes", storageLocation: source }),
  }));
  await backupToPath({ targetPath: process.env.ADO_TEST_PROFILE, fileName: "migration.zip", dataPath: source, dirs: ["book"], files: ["config/config.json", "config/books.db", "config/notes.db"] }, () => {});
  dialog.showOpenDialog = async () => ({ canceled: false, filePaths: [path.join(process.env.ADO_TEST_PROFILE, "migration.zip")] });
  return source;
};
global.adoTestReadMigration = () => {
  const Database = require("better-sqlite3");
  const base = path.join(app.getPath("userData"), "uploads", "data", "config");
  const books = new Database(path.join(base, "books.db"), { readonly: true });
  const notes = new Database(path.join(base, "notes.db"), { readonly: true });
  const result = { book: books.prepare("SELECT name FROM books WHERE key='migration'").get(), note: notes.prepare("SELECT notes FROM notes WHERE key='note'").get() };
  books.close();
  notes.close();
  return result;
};
app.whenReady().then(() => {
  session.defaultSession.webRequest.onBeforeRequest((details, callback) => {
    const external = /^https?:/.test(details.url);
    if (external) global.adoTestRequests.push(details.url);
    callback({ cancel: external });
  });
});
app.on("browser-window-created", (_event, win) => {
  win.show = () => {};
  win.hide();
  win.webContents.setBackgroundThrottling(false);
});
process.argv = [process.argv[0]];
require("../main.js");
