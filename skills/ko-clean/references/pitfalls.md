# 别人踩过的坑

每条写：发生了什么 → 怎么避开。标「自述」的是当事人说法，没有独立证实。

## 删错了

- **测试全绿，上线就挂。** AI 迁移模块时删了约 200 行「没人引用」的文件。这些文件只出现在定时任务配置的字符串里，运行时才拼路径加载。→ 先找仓库里有没有「按字符串加载」的机制，有就逐个核对它能加载到的文件；要删的文件都写进清单。[掘金，自述](https://juejin.cn/post/7680841873821138986)
- **自动删除把在用的代码删到了线上。** Meta 的自动清理遇到过看不懂的动态引用。他们的结论是漏删没关系，误删才严重。→ 拿不准就不删。[Meta 工程博客](https://engineering.fb.com/2023/10/24/data-infrastructure/automating-dead-code-cleanup/)
- **旧代码没删，旧开关又被拿来用。** Knight Capital 把旧功能的开关改作新用途，一台服务器漏更新，旧逻辑被激活，约 45 分钟亏损超过 4.6 亿美元。→ 开关下线时，代码和开关一起删；名字不复用。[美国证监会文件](https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf)
- **测试让死代码永远「活着」。** Google 判断是否在用时不看测试，只看真实运行记录。→ 测试调用不算产品在用；先排除刚加、还没接上的。[Google 测试博客](https://testing.googleblog.com/2023/04/sensenmann-code-deletion-at-scale.html)
- **文字搜索说有引用，其实在注释里。** 腾讯一个团队遇到过，后来改为按语法判断。→ 搜到名字要点开看。[腾讯文章转载](https://www.shaqiu.cn/tracking/practice%3Atencent%3Acode-governance-agent%3A20261214)
- **删一层，露出新的一层。** 同一篇文章：删掉接口后，只被它调用的函数也成了无用代码。→ 删完再扫。
- **调试包正常，正式包崩溃。** 正式构建会去掉没标记的反射入口。→ 动过反射、原生回调、后台入口的，要在正式包上验证。[Flutter #118608](https://github.com/flutter/flutter/issues/118608)

## AI 改坏了

- **搬代码时 `break` 写成了 `continue`。** AI 搬代码是「删一段、再写一段」，会抄错。人工评审没看出来，线上死循环宕机。→ 搬移单独一批，用 `scorecard.py --move` 逐行核对。[sketch.dev 复盘](https://blog.exe.dev/sketch/our-first-outage-from-llm-written-code)
- **搬函数时顺手「改进」，测试挂了就改测试。** → 搬就是搬，一个字不改；测试失败先怀疑自己。[claude-code #1638，自述](https://github.com/anthropics/claude-code/issues/1638)
- **「整理仓库」删掉了 6 GB 没提交的文件。** → 未跟踪的文件不碰。[codex #4969，自述](https://github.com/openai/codex/issues/4969)
- **收尾时把用户在别处的改动还原了。** 规则里写了不许，它还是做了。→ 收尾不跑 `git checkout` 一类命令。[codex #6187，自述](https://github.com/openai/codex/issues/6187)
- **拆分结算服务后重复计费。** 补测试到 68% 覆盖率，仍然把已出账的流水又算了一遍。→ 涉及钱的，用真实样例前后对数，不只看覆盖率；主流程最后拆。[掘金，自述](https://juejin.cn/post/7615893809168597044)
- **一口气做多步重构，成功率很低。** 一项 2025 年的评测里，AI 只完成 22%，限时的人完成 87%。→ 一步一验证。[RefactorBench](https://arxiv.org/abs/2503.07832)
- **行数漂亮，产品代码没少多少。** T3 Code 一次清理净删约 27 万行，产品代码只占约 8 千行，其余多是翻译排版和生成文件。→ 分开算。[t3code #62970](https://github.com/pingdotgg/t3code/pull/62970)

## 别的行业踩过的同类坑

- **单独删都没事，一起删就死。** 合成最小基因组时，两个基因互相顶替，逐个试都显示「不是必需」。最初按这种办法设计的八段里，只有一段能活。→ 互相顶替的只删一个，删完重新取证。[Science 2016](http://cba.mit.edu/docs/papers/16.04.minimal.pdf)
- **清掉一个，另一个失控。** 麦夸里岛清除野猫后，被猫压着的兔子猛增，大片植被被啃坏。→ 删之前问它在压着什么。[澳大利亚南极局](https://www.antarctica.gov.au/news/2009/lessons-learned-from-devastating-effects-of-cat-eradication-on-macquarie-island)
- **没人喊，不等于没人用。** 微软一个实验室下线服务器前先限制访问 2–4 周，等人来找。作者提醒：总该有几台被人喊，一台都没有，就说不清这办法有没有在起作用。→ 先证明记录点会响。[微软博客](https://learn.microsoft.com/en-us/archive/blogs/anitag/i-scream-you-scream-were-all-testing)
- **大部分代码很少再被打开。** 少数常改的文件占了 25%–70% 的缺陷。→ 合和理先做常改的；其余说得出好处的照样列。[Adam Tornhill](https://www.adamtornhill.com/articles/software-revolution/part1/index.html)
- **改继承最容易出事。** 一项研究里，约 15% 的缺陷修复可能由重构引起，上移方法和抽子类的比例更高。→ 先用组合。[Bavota 等，2012](https://people.lu.usi.ch/bavotg/papers/scam2012.pdf)

## 抽象过头了

- **共用函数越补越乱。** 合早了，之后每个新需求都加一个参数和一个分支，最后没人敢动。→ 抽错了就拆回去，别继续补。[Sandi Metz](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction)
- **代码少了一半，第二天被要求撤回。** 重复的图形代码被合得很漂亮，但后来各种图形都要特例，照那套抽象写会绕好几倍。作者也没先和原作者商量。→ 「更干净」不是理由；先问它们会不会各自变化。[Dan Abramov](https://overreacted.io/goodbye-clean-code/)
- **想用装饰器写 50 多行，同伴 10 行就解决了。** → 先写出最简单的版本，再比。[Joshua Kerievsky](https://www.industriallogic.com/papers/StopOverEngineering.pdf)
- **23 种里有 16 种，换门语言就更简单。** → 先看语言自带的写法。[Peter Norvig](https://www.norvig.com/design-patterns/design-patterns.pdf)
- **单例多半是坏味道。** 说这话的是设计模式原书作者之一。→ 优先用依赖注入。[Erich Gamma 访谈](https://www.informit.com/articles/article.aspx?p=1404056)
- **推倒重写，丢了多年修好的细节。** → 小步改，不整体重写。[Joel Spolsky](https://www.joelonsoftware.com/2000/04/06/things-you-should-never-do-part-i/)
