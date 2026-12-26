#!/usr/bin/env python3
"""Reproducible TheGhost build. Java 21 JDK + Python 3; no account credentials."""
import argparse, hashlib, os, pathlib, re, shutil, subprocess, urllib.request, zipfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
LIB = ROOT / "lib" / "compile"
CENTRAL = "https://repo.maven.apache.org/maven2/"
PAPER = "https://repo.papermc.io/repository/maven-public/io/papermc/paper/paper-api/1.21.4-R0.1-SNAPSHOT/"
DEPS = {
    "paper-api.jar": (PAPER+"paper-api-1.21.4-R0.1-20250925.065901-231.jar","3feb8489c6a603f5b7bb9f623cf67dae42b893827f8b5fedb2c2b69648c168a0"),
    "adventure-api.jar": (CENTRAL+"net/kyori/adventure-api/4.20.0/adventure-api-4.20.0.jar","14ce3a98f4d1814646cf44644a28ad4c9d6e12c58d83ee98b5ff5e755d4897cf"),
    "adventure-key.jar": (CENTRAL+"net/kyori/adventure-key/4.20.0/adventure-key-4.20.0.jar","e1a5c1127cd069014b90614a217cbbefbf854403bbd6de6a5d9174601b9f2511"),
    "examination-api.jar": (CENTRAL+"net/kyori/examination-api/1.3.0/examination-api-1.3.0.jar","c9237ffecb05428f6eff86216246ac70ce0b47b04c08ea7ca35020fde57f8492"),
    "examination-string.jar": (CENTRAL+"net/kyori/examination-string/1.3.0/examination-string-1.3.0.jar","7d01fc25a4bb3af0e1662685455f4541fbf4626216ea5846e455c1491e156b8c"),
    "bungeecord-chat.jar": (CENTRAL+"net/md-5/bungeecord-chat/1.20-R0.2/bungeecord-chat-1.20-R0.2.jar","5ea54c6a429331cc535f0bf912ce2aa1853b2f35e68e35d1ff3ef5e226e90596"),
    "guava.jar": (CENTRAL+"com/google/guava/guava/33.3.1-jre/guava-33.3.1-jre.jar","4bf0e2c5af8e4525c96e8fde17a4f7307f97f8478f11c4c8e35a0e3298ae4e90"),
    "snakeyaml.jar": (CENTRAL+"org/yaml/snakeyaml/2.2/snakeyaml-2.2.jar","1467931448a0817696ae2805b7b8b20bfb082652bf9c4efaed528930dc49389b"),
    "annotations.jar": (CENTRAL+"org/jetbrains/annotations/26.0.1/annotations-26.0.1.jar","2037be378980d3ba9333e97955f3b2cde392aa124d04ca73ce2eee6657199297"),
}
def hashfile(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def fetch():
    LIB.mkdir(parents=True,exist_ok=True)
    for name,(url,digest) in DEPS.items():
        p=LIB/name
        if p.is_file() and hashfile(p)==digest: continue
        req=urllib.request.Request(url,headers={"User-Agent":"TheGhost reproducible build"})
        with urllib.request.urlopen(req,timeout=45) as response: data=response.read(20*1024*1024+1)
        if len(data)>20*1024*1024 or hashlib.sha256(data).hexdigest()!=digest: raise RuntimeError("Dependency integrity mismatch: "+name)
        tmp=p.with_suffix(".tmp");tmp.write_bytes(data);tmp.replace(p)
def tool(name):
    if os.environ.get("JAVA_HOME"):
        p=pathlib.Path(os.environ["JAVA_HOME"])/"bin"/(name+(".exe" if os.name=="nt" else ""))
        if p.exists(): return str(p)
    return shutil.which(name) or name
def run(args): subprocess.run(args,cwd=ROOT,check=True)
def fresh_dir(p):
    if p.exists(): shutil.rmtree(p)
    p.mkdir(parents=True)
def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--fetch-only",action="store_true"); parser.add_argument("--test",action="store_true");parser.add_argument("--ecj",type=pathlib.Path,help="Optional explicit Eclipse compiler (testing with a JRE)")
    args=parser.parse_args();fetch()
    if args.fetch_only:return
    java=tool("java")
    compiler=[java,"-jar",str(args.ecj.resolve()),"-21"] if args.ecj else [tool("javac"),"--release","21"]
    cp=os.pathsep.join(str(LIB/x) for x in DEPS)
    classes=ROOT/"build"/"classes";fresh_dir(classes)
    sources=sorted(str(x) for x in (ROOT/"src").rglob("*.java"))
    run(compiler+["-encoding","UTF-8","-cp",cp,"-d",str(classes)]+sources)
    if args.test:
        test=ROOT/"build"/"selftest";fresh_dir(test)
        classpath=os.pathsep.join([str(classes),cp]); sources=sorted(str(x) for x in (ROOT/"tools"/"selftest").glob("*.java"))
        run(compiler+["-encoding","UTF-8","-cp",classpath,"-d",str(test)]+sources)
        for name in ("SelfTest","ProviderTest","RequestGateTest"):
            run([java,"-Dtheghost.repo="+str(ROOT),"-Dfile.encoding=UTF-8","-cp",os.pathsep.join([str(test),classpath]),"mcbot."+name])
    version=re.search(r"(?m)^version:\s*([\w.-]+)\s*$",(ROOT/"plugin.yml").read_text(encoding="utf-8")).group(1)
    dist=ROOT/"dist";dist.mkdir(exist_ok=True);output=dist/("theghost-"+version+".jar")
    temp=output.with_suffix(".tmp");entries={str(x.relative_to(classes)).replace(os.sep,"/"):x.read_bytes() for x in sorted(classes.rglob("*.class"))}
    for name in ("config.yml","plugin.yml"):entries[name]=(ROOT/name).read_bytes()
    entries["META-INF/MANIFEST.MF"]=b"Manifest-Version: 1.0\r\n\r\n"
    with zipfile.ZipFile(temp,"w",compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in sorted(entries.items()):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
    with zipfile.ZipFile(temp) as z:
        if z.testzip() or "plugin.yml" not in z.namelist(): raise RuntimeError("JAR verification failed")
    temp.replace(output)
    digest=hashfile(output);output.with_suffix(".jar.sha256").write_text(digest+"  "+output.name+"\n",encoding="ascii")
    print("Built",output.name,digest)
if __name__=="__main__":main()
