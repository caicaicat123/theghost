// Backward-compatible entry point; Python verifies every pinned dependency hash.
const {spawnSync}=require("node:child_process");
const path=require("node:path");
const p=spawnSync(process.platform==="win32"?"python":"python3",[path.join(__dirname,"build.py"),"--fetch-only"],{stdio:"inherit"});
if(p.error)throw p.error;
process.exit(p.status===null?1:p.status);
