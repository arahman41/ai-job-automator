"""Check whether the tracker's posting links are still open, using career-ops' free ATS/LinkedIn liveness check.

Usage: python tools/liveness_check.py [--status drafted,applied]
Needs Node and a clone of career-ops at ~/tools/career-ops with js-yaml, undici, dotenv installed
(see docs/SETUP_2026-11-11.md). It reads job_search_tracker.csv and prints active / expired / uncertain.
"""
import csv, os, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CO = os.path.join(os.path.expanduser("~"), "tools", "career-ops")
statuses = set((sys.argv[sys.argv.index("--status") + 1] if "--status" in sys.argv else "drafted,applied").split(","))
rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "job_search_tracker.csv"), encoding="utf-8"))
        if r["status"] in statuses and r["source"].startswith("http")]
tsv = os.path.join(tempfile.gettempdir(), "liveness_urls.tsv")
open(tsv, "w", encoding="utf-8").write("\n".join(r["company"] + "\t" + r["source"] for r in rows))
JS = r"""
import fs from 'fs';
const { checkLivenessViaApi } = await import('./liveness-api.mjs');
const NL = String.fromCharCode(10), TAB = String.fromCharCode(9);
const rows = fs.readFileSync(process.env.URLS,'utf8').split(NL).filter(Boolean).map(l=>l.split(TAB));
for (const [co,url] of rows) {
  let r; try { r = await checkLivenessViaApi(url); } catch(e){ r={result:'error',code:'-',reason:String(e.message).slice(0,80)}; }
  console.log(co.padEnd(24), r ? r.result+' ('+r.code+')' : 'not-checkable-by-api (confirm on the careers page)');
  await new Promise(s=>setTimeout(s,1500));
}
"""
sys.exit(subprocess.run(["node", "--input-type=module", "-e", JS], cwd=CO, env={**os.environ, "URLS": tsv}).returncode)
