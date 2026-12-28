# 代码背后 · Behind the Code Weekly

每周读几段真实的编译器测试。先猜结果，再展开上游的断言或诊断，最后改一行，看看结论还成不成立。

**本期先猜：** 两行 `static_assert`，换个顺序就能编过。问题出在模板里，还是在 Clang 里？[看看为什么只改了一个 `if` →](weekly/2026-W51.md)

## 周刊目录

<!-- archive:start -->
- [2026-W52 · 5 道编译器测试阅读题](weekly/2026-W52.md)
- [2026-W51 · 多套一层 concept，`decltype(V)` 会变吗？](weekly/2026-W51.md)
- [2026-W50 · 同样是「hi」，为什么不是同一种类型？](weekly/2026-W50.md)
<!-- archive:end -->

## 怎样读一个测试？

| 选题 | 先看哪里 | 试着回答 |
| --- | --- | --- |
| C · Clang 诊断 | `expected-error` 和附近的 `expected-note` | 为什么编译器必须在这里报错？ |
| C++ · 语言与标准库 | `static_assert` | 断言里的 `!` 能删吗？换个语言版本呢？ |
| LLVM IR · 优化 | `RUN:` 的优化选项和 `CHECK:` 的预期输出 | 优化前后，`ret` 返回的值是怎么得到的？ |

选题从 [LLVM 项目](https://github.com/llvm/llvm-project) 开始。每周一生成候选题，编辑审阅后合并发布。每题都能回到原始提交，不必下载整个仓库。

欢迎[推荐一个测试](https://github.com/Mintonmu/Behind-the-Code-Weekly/issues/new)，附上源码链接和你想问的问题。其他语言也欢迎！想补充讲解或参与审稿？请看[投稿与维护](CONTRIBUTING.md)。

本刊独立编写，非 LLVM 官方刊物。归档方式参考[科技爱好者周刊](https://github.com/ruanyf/weekly)和 [This Week in Rust](https://github.com/rust-lang/this-week-in-rust)。
