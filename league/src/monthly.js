/* 確定した各投票の差分を月別成績に反映する。元の投票や登録は変更しない。 */
import { judge } from "./versus.js";

const fields = ["n","hits","ret","win","lose","draw"];
const columns = fields.map(k=>k+" INTEGER NOT NULL").join(",");
export function initMonthly(v) {
  v.run(`CREATE TABLE IF NOT EXISTS vs_sync_days(
    date TEXT PRIMARY KEY,due INTEGER NOT NULL,cursor INTEGER NOT NULL DEFAULT 0,
    dirty INTEGER NOT NULL DEFAULT 1,failures INTEGER NOT NULL DEFAULT 0,
    refresh_after INTEGER NOT NULL DEFAULT 0,closing_ready INTEGER NOT NULL DEFAULT 0,
    pending INTEGER NOT NULL DEFAULT 0,rescan INTEGER NOT NULL DEFAULT 0)`);
  v.run("CREATE INDEX IF NOT EXISTS vs_sync_due ON vs_sync_days(due,date)");
  v.run("CREATE TABLE IF NOT EXISTS vs_meta(k TEXT PRIMARY KEY)");
  v.run("CREATE TABLE IF NOT EXISTS vs_sync_paths(date TEXT NOT NULL,path TEXT NOT NULL,PRIMARY KEY(date,path))");
  v.run("CREATE INDEX IF NOT EXISTS vs_picks_date_path ON vs_picks(date,path)");
  v.run(`CREATE TRIGGER IF NOT EXISTS vs_queue_pick AFTER INSERT ON vs_picks BEGIN
    INSERT OR IGNORE INTO vs_sync_paths VALUES(NEW.date,NEW.path);
    INSERT INTO vs_sync_days(date,due) VALUES(NEW.date,0) ON CONFLICT(date) DO UPDATE SET
      dirty=1,rescan=(cursor>0),closing_ready=0;
    END`);
  v.run(`CREATE TRIGGER IF NOT EXISTS vs_queue_update AFTER UPDATE OF number ON vs_picks
    WHEN NEW.number<>OLD.number BEGIN
      UPDATE vs_sync_days SET dirty=1,rescan=(cursor>0),closing_ready=0 WHERE date=NEW.date;
    END`);
  v.run(`CREATE TRIGGER IF NOT EXISTS vs_queue_remove AFTER DELETE ON vs_picks BEGIN
    DELETE FROM vs_sync_paths WHERE date=OLD.date AND path=OLD.path AND
      NOT EXISTS(SELECT 1 FROM vs_picks WHERE date=OLD.date AND path=OLD.path);
    END`);
  v.run("CREATE TABLE IF NOT EXISTS vs_month_scores(ym TEXT NOT NULL,user_id TEXT NOT NULL,"+columns+",PRIMARY KEY(ym,user_id))");
  v.run("CREATE TABLE IF NOT EXISTS vs_scored(ym TEXT NOT NULL,user_id TEXT NOT NULL,path TEXT NOT NULL,"+columns+",PRIMARY KEY(user_id,path))");
  const plus=fields.map(k=>k+"="+k+"+excluded."+k).join(",");
  const minus=fields.map(k=>k+"="+k+"-OLD."+k).join(",");
  v.run("CREATE TRIGGER IF NOT EXISTS vs_score_add AFTER INSERT ON vs_scored BEGIN INSERT INTO vs_month_scores VALUES(NEW.ym,NEW.user_id,"+
    fields.map(k=>"NEW."+k).join(",")+") ON CONFLICT(ym,user_id) DO UPDATE SET "+plus+"; END");
  v.run("CREATE TRIGGER IF NOT EXISTS vs_score_del AFTER DELETE ON vs_scored BEGIN UPDATE vs_month_scores SET "+minus+" WHERE ym=OLD.ym AND user_id=OLD.user_id; END");
  if (!v.one("SELECT k FROM vs_meta WHERE k='monthly-1'")) {
    v.run("INSERT OR IGNORE INTO vs_sync_paths SELECT DISTINCT date,path FROM vs_picks");
    v.run("INSERT OR IGNORE INTO vs_sync_days(date,due) SELECT DISTINCT date,0 FROM vs_picks");
    v.run("INSERT INTO vs_meta VALUES('monthly-1')");
  }
}
export function gradeChunk(v,date,size=200) {
  const job=v.one("SELECT cursor,dirty,rescan,pending FROM vs_sync_days WHERE date=?",date);
  if (!job.dirty) return false;
  const rows=v.all("SELECT p.rowid AS seq,p.user_id,p.path,p.number,r.ai,r.fin,r.win,s.state FROM vs_picks p LEFT JOIN vs_results r ON r.path=p.path LEFT JOIN vs_result_versions s ON s.path=p.path WHERE p.date=? AND p.rowid>? ORDER BY p.rowid LIMIT ?",date,job.cursor,size);
  const ym=date.slice(0,4)+"-"+date.slice(4,6);
  let pending = job.cursor ? job.pending : 0;
  for (const x of rows) {
    const j=x.fin && judge(x.number,{ai:x.ai,fin:JSON.parse(x.fin),win:JSON.parse(x.win),state:x.state});
    v.run("DELETE FROM vs_scored WHERE user_id=? AND path=?",x.user_id,x.path);
    if (!j || j.pending) pending++;
    else v.run("INSERT INTO vs_scored VALUES(?,?,?,?,?,?,?,?,?)",ym,x.user_id,x.path,Number(j.counted),Number(!!j.hit),j.ret || 0,Number(j.vs==="win"),Number(j.vs==="lose"),Number(j.vs==="draw"));
  }
  const more=rows.length===size;
  v.run("UPDATE vs_sync_days SET cursor=?,dirty=?,rescan=?,pending=? WHERE date=?",
    more?rows.at(-1).seq:0, Number(more || job.rescan>0), more?job.rescan:0, pending, date);
  v.boardCache.clear();
  return more || job.rescan>0;
}
