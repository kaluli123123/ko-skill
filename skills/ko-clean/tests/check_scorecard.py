"""scorecard.py 的回归用例：每条都是评审时骗过它、或让它误报过的写法。改了脚本就跑：python3 check_scorecard.py"""
import subprocess, sys, tempfile, shutil, time
from pathlib import Path
S = Path(__file__).resolve().parents[1] / "scripts" / "scorecard.py"
bad = 0
def sh(d, *c): return subprocess.run(c, cwd=d, capture_output=True, encoding="utf-8")
def case(name, before, after, want, text="", args=(), cfg=(), sub=".", no="", hook=None):
    """after 的值为 None 表示删除"""
    global bad
    d = Path(tempfile.mkdtemp())
    sh(d,"git","init","-q"); sh(d,"git","config","user.email","a@b"); sh(d,"git","config","user.name","a")
    def put(files):
        for k,v in files.items():
            p=d/k
            if v is None: p.unlink()
            else: p.parent.mkdir(parents=True,exist_ok=True); p.write_text(v, encoding="utf-8")
    put({"keep.txt":"k",**before}); sh(d,"git","add","-A"); sh(d,"git","commit","-qm","x")
    for k,v in cfg: sh(d,"git","config",k,v)
    if hook: hook(d)
    put(after)
    def go(s): 
        t=time.time(); r=subprocess.run([sys.executable,s,"HEAD",*args],cwd=d/sub,capture_output=True,encoding="utf-8",timeout=60); return r,time.time()-t
    r,t=go(S); out=r.stdout+r.stderr
    ok = r.returncode==want and text in out and (not no or no not in out) and t<5
    bad += not ok
    print("OK " if ok else "BAD", name, r.returncode)
    if not ok: print("   want",want,text,"\n   "+out.replace("\n","\n   "))
    shutil.rmtree(d)
T="void main(){\n test('a',(){\n  expect(\n   f(1),\n   2,\n  );\n });\n}\n"
# 路径
ds={"pkg/lib/a.dart":"int a()=>1;\n","pkg/lib/b.dart":"int b()=>1;\n"}
sw="void a(){ try { x(); } catch (_) {} }\n"
case("only 子目录",ds,{"pkg/lib/a.dart":sw},1,"吞掉错误",["--only","lib/a.dart"],sub="pkg")
case("only 错路径",ds,{"pkg/lib/a.dart":sw},2,"没有匹配",["--only","pkg/lib/a.dart"],sub="pkg")
case("only 两次",ds,{"pkg/lib/a.dart":sw,"pkg/lib/b.dart":"int b()=>2;\n"},1,"吞掉错误",["--only","pkg/lib/a.dart","--only","pkg/lib/b.dart"])
case("only 排除草稿",ds,{"pkg/lib/a.dart":sw,"pkg/lib/b.dart":"int b()=>2;\n"},0,"",["--only","pkg/lib/b.dart"])
case("only 外有删除",ds,{"pkg/lib/a.dart":None,"pkg/lib/b.dart":"int b()=>2;\n"},0,"--only 之外还有",["--only","pkg/lib/b.dart"])
for k in ("diff.noprefix","diff.mnemonicPrefix"): case(k,ds,{"pkg/lib/a.dart":sw},1,"吞掉错误",cfg=[(k,"true")])
case("引号文件名",{'lib/a"b.dart':"int a=1;\n"},{'lib/a"b.dart':sw},1,"吞掉错误")
case("中文空格文件名",{'lib/中 文.dart':"int a=1;\n"},{'lib/中 文.dart':sw},1,"吞掉错误")
# 测试
case("多行期望改弱",{"test/a_test.dart":T},{"test/a_test.dart":T.replace("2,","3,")},1,"原有测试")
case("只重新折行",{"test/a_test.dart":T},{"test/a_test.dart":"void main(){\n test('a',(){\n  expect(f(1), 2);\n });\n}\n"},0)
case("新增用例",{"test/a_test.dart":T},{"test/a_test.dart":T[:-2]+" test('b',(){ expect(f(2),3); });\n}\n"},0)
case("Skip 注解",{"test/a_test.dart":T},{"test/a_test.dart":"@Skip('x')\n"+T},1,"跳过")
case("skip 参数",{"test/a_test.dart":T},{"test/a_test.dart":T.replace("});\n}","}, skip: 'x');\n}")},1,"跳过")
case("注释掉测试",{"test/a_test.dart":T},{"test/a_test.dart":"/*\n"+T+"*/\n"},1,"少了 1")
case("改名后不再运行",{"test/a_test.dart":T},{"test/a_test.dart":None,"test/a_tests.dart":T},1,"自动找到")
case("测试正常改名",{"test/a_test.dart":T},{"test/a_test.dart":None,"test/b_test.dart":T},0)
case("快照",{"src/__snapshots__/a.snap":"1\n"},{"src/__snapshots__/a.snap":"2\n"},1,"基准")
case("golden",{"test/goldens/a.png":"1"},{"test/goldens/a.png":None},1,"基准")
case("iOS 测试目录",{"AppTests/A.swift":"func testA(){ XCTAssertEqual(f(),1) }\n"},{"AppTests/A.swift":"func testA(){ XCTAssertEqual(f(),2) }\n"},1,"原有测试")
case("latest 不是测试",{"latest/a.py":"a=1\n"},{"latest/a.py":"a=2\n"},0,"产品")
# 吞错
def sws(name,ext,code,hit): case("吞错 "+name,{"lib/a."+ext:"\n"},{"lib/a."+ext:code},1 if hit else 0,"吞掉错误" if hit else "",no="" if hit else "吞掉错误")
sws("块注释","ts","try{a()}catch(e){/* ok */}\n",1); sws("返回[]","ts","try{a()}catch(e){ return [] }\n",1)
sws("带类型","dart","void f(){ try{a();} on io.IOException { } }\n",1); sws("catchError","dart","f().catchError((_) => null);\n",1)
sws("catch e=>null","ts","f().catch(e => null)\n",1); sws("catch ()=>({})","ts","f().catch(() => ({}))\n",1)
sws("py 空串","py","try:\n    a()\nexcept X:  # no\n    return ''\n",1)
sws("重新抛","ts","try{a()}catch(e){ throw e }\n",0); sws("记日志","ts","f().catch(log)\n",0); sws("catch handle","ts","f().catch(e => handle(e))\n",0)
sws("mixin","dart","class A{}\nmixin M on A {}\n",0)
sws("extension","dart","class A{\n}\nextension E on A {}\n",0)
sws("斜杠横幅","dart","void f(){ try{a();} catch(e) {\n"+"/"*76+"\n b(); } }\n",0)
sws("catch 里多行注释","ts","try{a()}catch(e){\n"+"// x\n"*60+" b() }\n",0)
move={"lib/a.ts":"function a(){\n try{x()}catch(e){}\n}\n"}
case("吞错只是搬家",move,{"lib/a.ts":None,"lib/b.ts":move["lib/a.ts"]},0,no="")
case("吞错一减一增",{"lib/a.ts":"try{x()}catch(e){}\n"},{"lib/a.ts":"try{yy()}catch(e){}\n"},0,"改写过")
# 绕过
case("注释 any",{"a.ts":"\n"},{"a.ts":"// note: any value\nlet a=1\n"},0)
case("Record any",{"a.ts":"\n"},{"a.ts":"let a: Record<string, any> = {}\n"},1,"绕过")
case("unknown as",{"a.ts":"\n"},{"a.ts":"let a = b as unknown as C\n"},1,"绕过")
case("any( 函数",{"a.ts":"\n"},{"a.ts":"f(a, any(b))\n"},0)
case("ts-ignore",{"a.ts":"\n"},{"a.ts":"// @ts-ignore\nlet a=1\n"},1,"绕过")
# 依赖
P="name: x\nversion: 1.0.0\ndependencies:\n  http: ^1.0.0\n"
case("pubspec 版本号",{"pubspec.yaml":P},{"pubspec.yaml":P.replace("1.0.0\nd","1.0.1\nd")},0)
case("pubspec 新依赖",{"pubspec.yaml":P},{"pubspec.yaml":P+"  dio: ^5.0.0\n"},1,"dio")
case("package 分组",{"package.json":'{"devDependencies":{"a":"1"}}'},{"package.json":'{"dependencies":{"a":"1"}}'},1,"dependencies a")
case("package 数组",{"package.json":'{}'},{"package.json":'[]'},0)
case("gradle",{"app/build.gradle":"dependencies {\n}\n"},{"app/build.gradle":"dependencies {\n implementation 'a:b:1'\n}\n"},1,"a:b:1")
case("gradle 版本号",{"app/build.gradle.kts":"versionCode = 1\n"},{"app/build.gradle.kts":"versionCode = 2\n"},0)
# 搬移
F="void f(){\n  a();\n  while(x){\n    if(y) break;\n  }\n  b();\n}\n"
mv=["--move"]
case("忠实搬+导入",{"lib/a.dart":"import 'z.dart';\n"+F+"void g(){\n  c();\n}\n"},{"lib/a.dart":"import 'b.dart';\nvoid g(){\n  c();\n}\n","lib/b.dart":"import 'y.dart';\n"+F},0,"都一致",mv)
case("break→continue",{"lib/a.dart":F},{"lib/a.dart":None,"lib/b.dart":F.replace("break","continue")},1,"搬移走样",mv,no="没有红灯")
case("换序",{"lib/a.dart":F},{"lib/a.dart":F.replace("  a();\n","").replace("  b();\n","  b();\n  a();\n")},1,"",mv)
case("缩进移出",{"a.py":"def f():\n    if x:\n        a()\n        b()\n"},{"a.py":"def f():\n    if x:\n        a()\n    b()\n"},1,"",mv)
for e in ("kts","scss","mts"): case("搬移 ."+e,{"a."+e:"aaa\nbbb\n"},{"a."+e:"aaa\nccc\n"},1,"ccc",mv)
case("没核对的列出",{"a.dart":F,"c.json":"1"},{"c.json":"2"},0,"c.json",mv)
case("类型名",{"a.dart":"\n"},{"a.dart":"mixin class Foo {}\nextension type Bar(int i) {}\nextension on String {}\n"},0,"Foo, Bar\n")
# 其他
def submodule(d):
    s=d/"sub"; s.mkdir(); sh(s,"git","init","-q"); (s/"a").write_text("1"); sh(s,"git","add","a"); sh(s,"git","-c","user.name=a","-c","user.email=a@b","commit","-qm","a")
    sh(d,"git","add","sub"); sh(d,"git","commit","-qm","s"); (s/"a").write_text("2"); sh(s,"git","-c","user.name=a","-c","user.email=a@b","commit","-qam","b")
case("子模块",ds,{"pkg/lib/a.dart":"int a()=>2;\n"},0,hook=submodule)
case("符号链接",{"lib/a.dart":"int a=1;\n"},{},0,hook=lambda d:(d/"lib/l.dart").symlink_to("/etc/hosts"))
d=Path(tempfile.mkdtemp()); sh(d,"git","init","-q"); r=sh(d,sys.executable,S,"nope"); shutil.rmtree(d); print("OK " if r.returncode==2 else "BAD","错提交号",r.returncode); bad+=r.returncode!=2

M=["--move"]
mv=lambda a,b:({"lib/a.ts":a,"lib/b.ts":"\n"},{"lib/a.ts":None,"lib/b.ts":b})
case("export const 改值",*mv("export const LIMIT = 10;\nexport const B = 1;\n","export const LIMIT = 99;\nexport const B = 1;\n"),1,"搬移走样",M)
case("from: 改值",{"lib/a.dart":"f() => g(\n  from: 0.0,\n);\n"},{"lib/a.dart":None,"lib/b.dart":"f() => g(\n  from: 9.0,\n);\n"},1,"搬移走样",M)
case("导入和多行导入不报",*mv("export const B = 1;\n","import x from 'x';\nimport {\n  a,\n  c,\n} from 'y';\nexport * from 'z';\nexport const B = 1;\n"),0,"都一致",M)
case("py 多行导入",{"a.py":"def f():\n    return 1\n"},{"a.py":None,"b.py":"from x import (\n    a,\n    b,\n)\ndef f():\n    return 1\n"},0,"都一致",M)
case("多行字符串空行",{"lib/a.dart":"const s = '''\na\n\nb\n''';\n"},{"lib/a.dart":None,"lib/b.dart":"const s = '''\na\nb\n''';\n"},1,"搬移走样",M)
case("普通空行不报",{"lib/a.dart":"int a = 1;\n\nint b = 2;\n"},{"lib/a.dart":None,"lib/b.dart":"int a = 1;\nint b = 2;\n"},0,"都一致",M)
case("方括号路径",{"api/[id].ts":"a\n","api/i.ts":"b\n"},{"api/[id].ts":"a2\n","api/i.ts":"try{a()}catch(e){}\n"},0,"",["--only","api/[id].ts"],no="吞掉")
case("image/* 后吞错",{"lib/a.ts":"\n"},{"lib/a.ts":"const t='image/*';\ntry{a()}catch(e){}\nconst u='*/';\n"},1,"吞掉错误")
case("字符串里 //",{"lib/a.ts":"\n"},{"lib/a.ts":"const t=\"//\"; try{a()}catch(e){}\n"},1,"吞掉错误")
case("网址",{"lib/a.ts":"\n"},{"lib/a.ts":"const t='https://a.b/c'; const n: number = 1;\n"},0)
case("文字里 as any",{"lib/a.ts":"\n"},{"lib/a.ts":"const t='type as any'; const u='Choose one, any time';\n"},0)
case("真 as any",{"lib/a.ts":"\n"},{"lib/a.ts":"const t=(x as any);\n"},1,"绕过")
def sw(n,e,c,h): case("吞错 "+n,{"lib/a."+e:"\n"},{"lib/a."+e:c},1 if h else 0,"吞掉错误" if h else "",no="" if h else "吞掉")
sw("泛型空表","dart","f(){ try{a();}catch(e){ return <String>[]; } }\n",1)
sw("const 泛型","dart","f(){ try{a();}catch(e){ return const <String, int>{}; } }\n",1)
sw("onError","dart","f().onError((_, __) => null);\n",1); sw("ignore","dart","f().ignore();\n",1)
sw("suppress","py","with contextlib.suppress(Exception):\n    a()\n",1)
sw("返回文字","ts","try{a()}catch(e){ return 'bad' }\n",0)
sw("onError 记日志","dart","f().onError((e, s) => log(e));\n",0)
case("pyright",{"a.py":"a=1\n"},{"a.py":"a=1  # pyright: ignore\n"},1,"绕过")
TT={"test/a_test.dart":T}
case("提前返回",TT,{"test/a_test.dart":T.replace("  expect(","  return;\n  expect(")},1,"提前返回")
case("if return",TT,{"test/a_test.dart":T.replace("  expect(","  if (x) return;\n  expect(")},1,"提前返回")
P="def test_a():\n    assert f() == 'a b'\n"
case("py markSkip",{"test_a.py":P},{"test_a.py":P.replace("    assert","    self.skipTest('')\n    assert")},1,"跳过")
case("期望里空格",{"test_a.py":P},{"test_a.py":P.replace("a b","ab")},1,"原有测试")
case("期望里逗号",TT|{"test/b_test.dart":"void main(){test('a',(){expect(f(),'a;b');});}\n"},{"test/b_test.dart":"void main(){test('a',(){expect(f(),'a ;b');});}\n"},1,"原有测试")
case("补尾逗号",{"test/a_test.dart":"void main(){ test('a',(){ expect(f({1}),g(1)); var x={'a':1,'b':2}; }); }\n"},{"test/a_test.dart":"void main(){\n test('a',(){\n  expect(f({1,}),g(1,),);\n  var x={\n 'a':1,\n 'b':2,\n};\n }); }\n"},0)
for f,b,a in (("analysis_options.yaml","a: 1\n","a: 2\n"),("tsconfig.json","{\"strict\":true}","{}"),(".eslintrc.json","{}","{\"a\":1}"),("pkg/jest.config.ts","a","b")):
    case("配置 "+f,{f:b},{f:a},1,"检查或测试的配置")
case("scripts",{"package.json":'{"scripts":{"test":"jest"}}'},{"package.json":'{"scripts":{"test":"true"}}'},1,"依赖清单")
case("行内 yaml",{"pubspec.yaml":"name: a\ndependencies: {}\n"},{"pubspec.yaml":"name: a\ndependencies: {http: any}\n"},1,"依赖清单")
case("overrides",{"a.txt":""},{"pubspec_overrides.yaml":"dependency_overrides:\n  a: 1\n"},1,"依赖清单")
case("pubspec 版本不报",{"pubspec.yaml":"name: a\nversion: 1.0.0\n"},{"pubspec.yaml":"name: a\nversion: 1.0.1\n"},0)
case("l10n 手写",{"lib/l10n/helper.dart":"\n"},{"lib/l10n/helper.dart":"f(){try{a();}catch(e){}}\n"},1,"吞掉")
case("l10n 生成",{"lib/l10n/app_localizations_en.dart":"\n"},{"lib/l10n/app_localizations_en.dart":"f(){try{a();}catch(e){}}\n"},0)
case("e2e",{"e2e/a.ts":"it('a',()=>{expect(1)})\n"},{"e2e/a.ts":"\n"},1,"用例少了")
# 大小写改名
def ren(d): (d/"lib/Foo.dart").rename(d/"lib/foo.dart")
case("大小写改名",{"lib/Foo.dart":"class A{}\nvoid f(){try{a();}catch(e){}}\n"},{},0,"",hook=ren)
def gm(d): sh(d,"git","mv","lib/Foo.dart","lib/foo.dart")
case("git mv 大小写改名",{"lib/Foo.dart":"class A{}\nvoid f(){try{a();}catch(e){}}\n"},{},0,"",hook=gm)
C="void f(){ try{a();}catch(e){} }\n"
case("死代码不抵消吞错",{"lib/dead.dart":C+"// ignore: x\n","lib/live.dart":"\n"},{"lib/dead.dart":None,"lib/live.dart":"int pay(r){ try{return (r as dynamic).b;}catch(err){} }\n"},1,"吞掉错误多了 1")
case("原样搬走吞错",{"lib/d.dart":C,"lib/live.dart":"\n"},{"lib/d.dart":None,"lib/live.dart":C},0,"")
case("同文件改写吞错",{"lib/d.dart":C},{"lib/d.dart":C.replace("f()","g()")},0,"改写过的")
case("测试改名并补空文件",{"test/a_test.dart":T},{"test/a_test.dart":None,"test/a_helper.dart":T,"test/new_test.dart":"// x\n"},1,"自动找到")
case("删一个用例只报用例",{"test/a_test.dart":T+T.replace("main","m2")},{"test/a_test.dart":T},1,"用例少了 1",no="自动找到")
L="def f(object):\n    for item in object:\n        a(item)\n        b(item)\n"
case("object 循环换序",{"a.py":L},{"a.py":None,"b.py":"def f(object):\n    for item in object:\n        b(item)\n        a(item)\n"},1,"搬移走样",M)
case("删 yaml 行尾注释",{"pubspec.yaml":"name: a\ndependencies:\n  http: 1.0.0 # x\n"},{"pubspec.yaml":"name: a\ndependencies:\n  http: 1.0.0\n"},0)

TT={"test/a_test.dart":T}
case("断言外包 if",TT,{"test/a_test.dart":T.replace("  expect(\n   f(1),\n   2,\n  );","  if (f(1) != null) { expect(f(1), 2); }")},1,"确认原有断言")
P="def test_a():\n    self.assertIsNotNone(v)\n"
case("py 断言外包 if",{"test_a.py":P},{"test_a.py":P.replace("    self","    if v is not None:\n        self")},1,"确认原有断言")
case("新用例带 if",TT,{"test/a_test.dart":T[:-2]+" test('b',(){ if (x) { expect(f(2),3); } });\n}\n"},0,"确认断言都会执行")
case("标题里有 if",{"test/a_test.dart":T},{"test/a_test.dart":T.replace("f(1)","g(1)")},1,no="提前返回")
case("新增配置未跟踪",{"lib/a.dart":"\n"},{"analysis_options.yaml":"a: 1\n"},1,"检查或测试的配置")
case("无分号导入",*mv("import './init.ts'\nexport const price = 10\nconst s = `a;`\n","import './init.ts'\nexport const price = 100\nconst s = `a;`\n"),1,"搬移走样",M)
case("dart 多行 show",{"lib/a.dart":"import 'x.dart'\n    show A,\n        B;\nint a = 1;\n"},{"lib/a.dart":None,"lib/b.dart":"import 'y.dart'\n    if (dart.library.io) 'z.dart'\n    show A,\n        C;\nint a = 1;\n"},0,"都一致",M)
AN="return raw as any;\n"
case("同文字跨文件",{"lib/p.ts":AN,"lib/l.ts":"\n"},{"lib/p.ts":None,"lib/l.ts":AN},0,"别处删掉")
case("同文字跨文件 move",{"lib/p.ts":AN,"lib/l.ts":"\n"},{"lib/p.ts":None,"lib/l.ts":AN},0,"",M,no="别处删掉")
R="f() async { try { await g(); } catch (e) { rethrow; } }\n"
case("rethrow 变日志",{"lib/a.dart":R},{"lib/a.dart":R.replace("rethrow","print(e)")},1,"现在不抛了")
case("删掉整个函数",{"lib/a.dart":R+"int b=1;\n"},{"lib/a.dart":"int b=1;\n"},0,no="现在不抛了")
PY="def f():\n    try:\n        g()\n    except X as e:\n        log(e)\n        raise\n"
case("py raise 变日志",{"a.py":PY},{"a.py":PY.replace("        raise\n","")},1,"现在不抛了")
case("测试改导入路径",{"a.test.ts":"import { price } from './p';\ntest('a',()=>{expect(price).toBe(1)})\n"},{"a.test.ts":"import { price } from './s/p';\ntest('a',()=>{expect(price).toBe(1)})\n"},0)
print("失败", bad)
sys.exit(bool(bad))
