# 找候选的命令

全部临时运行，不写进项目依赖和配置。会安装或生成文件的，在临时副本里跑。命令跑不成就写「没扫到」，不能当作「没有」。

## 无用代码

**Dart / Flutter**（已在真实项目实测）

```bash
python3 ~/.agents/skills/ko-clean/scripts/dart_unused.py <pubspec.yaml 所在目录> [--json]
```

- 自动复制到临时目录，先只扫产品代码，再加上测试和工具目录。大仓库要几分钟。
- `dart analyze` 查不出没人用的公开类和公开函数，不能代替它。
- 总是扫整个项目，点名目录时自己从结果里挑。
- 只查顶层声明。类里的方法、字段和接口成员用 LSP 逐个查引用；没有 LSP 就按方法名搜，再点开核对。
- 首次运行会把工具装到 `~/.cache/ko-clean`，Dart 也会更新自己的缓存；原项目不受影响。
- 按平台条件导入的文件会误报，脚本已单列。只被自己引用的类（`copyWith`、单例）也单列。
- 几个类互相引用、外面没人用的，扫不出来，要自己看。
- 入口不在 `lib`、`bin`、`web` 里的（如 `app/`、`example/`），会列在「只在…里用到」，先核对再说。

**TypeScript / JavaScript**（已实测，误报多）

```bash
npx --yes knip@latest --no-progress --no-exit-code
```

- 需要已装好 `node_modules`。
- 没配置入口时，测试文件和 HTML 里引用的脚本会整批报成没用。先看 `package.json` 的脚本和 HTML，再判断。

**Python**（已实测，误报多）

```bash
uvx vulture <源码目录> --min-confidence 60 --exclude .venv
uvx ruff check --select F401,F811,F841,ERA001 <源码目录>
```

- Pydantic 的 `model_config`、校验方法、框架路由和 ORM 字段会误报。

**其他语言**（小样例上实测过；`cargo machete` 和 Gradle 没测成）

| 语言 | 命令 |
|---|---|
| Rust | `cargo clippy --all-targets`；没用的依赖用 `cargo machete` |
| Go | `staticcheck -checks U1000 ./...` |
| Java | 编译器警告；Maven 用 `mvn dependency:analyze`（别加 `-q`，会把结果藏掉），Gradle 项目看有没有 `buildHealth` 任务，没有就逐个搜导入 |

## 重复代码

```bash
npx --yes jscpd@latest <源码目录> --min-tokens 60 --min-lines 6 \
  --ignore '**/*.g.dart,**/*.freezed.dart,**/l10n/**' --reporters console
```

看到重复先分三种：

- **接口和实现的方法签名相同**：正常，不合。
- **结构像，规则不同**：不合。
- **规则相同**：列为「合」的候选。

点名目录时，把它的调用方和同类模块一起扫，重复常在目录外面。它只找得到文字相近的重复。同一规则用不同写法实现的，要按业务词搜（金额、时长、权限）。

## 哪里改得最勤

```bash
git -c core.quotePath=false log --since='6 months ago' --no-merges --format= --name-only -- <源码目录> \
  | sed '/^$/d' | sort | uniq -c | sort -rn | head -30
```

- 先看最早的提交够不够半年：`git log --reverse --format=%as | head -1`。浅克隆的历史不完整，不能用。
- 批量格式化、搬文件和生成文件的改动不算热度。
- 搬过家的文件用 `git log --follow` 单独看。
- 只用来排先后，不当门槛。改得勤不等于该抽象，要说得出一次真实的改动。

## 先观察再删

只用于静态查不清、线上日志看得到的代码。没有线上日志就直接问用户，不放记录点。

1. 在可疑入口放一条记录，复用项目现有的日志，只记名字和版本，不记用户数据。旁边写到期日和负责人。
2. 先手动触发一次，确认日志真的收得到。没响过的警铃，安静不说明问题。
3. 观察期要盖过它最慢的使用周期：月结的至少一个多月，年结的等过年结。客户端还要算上旧版本和离线用户。
4. 响了就保留，并记下谁在用。到期没响只说明该复查，不等于能删：先核对还在用的每个版本都带着记录点、日志没丢、周期真的走完了，再交给用户定。
5. 到期没人处理，不自动删，提醒用户决定。

## 其余各类

| 找什么 | 怎么找 |
|---|---|
| 空转代理 | 找只有一行转发的方法、只包一个字段的类；看名字带 Proxy、Wrapper、Manager、Delegate、Service 的。隔开两层或第三方库的不算 |
| AI 冗余 | 看本次改动；注释复述下一行、`catch` 后返回空值、`as any`、`as dynamic` |
| 多余依赖 | 逐个依赖搜导入；构建插件和代码生成器不会出现导入，别误删 |
| 多种写法 | 搜同一概念的多个名字、相同字面量、同名映射 |
| 过大 | 按行数排序只用来定先看谁；生成代码和文案不算 |
| 散落分支 | 搜对同一枚举的 `switch`，按枚举名数出现在几个文件 |
| 分层 | 看界面层是否导入数据库或网络包，下层是否导入上层 |
