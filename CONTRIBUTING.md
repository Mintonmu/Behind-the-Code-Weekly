# 投稿与维护

推荐选题时，请附上固定到提交的测试链接、你的预测，以及最让你意外的地方。跨语言投稿也欢迎。精读文章可以参考[创刊号](weekly/2026-W50.md)：把案例改写到可独立验证，标明编译选项，解释原因，再给一个只改一处的反例。

## 每周审稿

1. 仓库维护者在 [Settings → Actions → General](https://github.com/Mintonmu/Behind-the-Code-Weekly/settings/actions) 的 Workflow permissions 下启用 **Allow GitHub Actions to create and approve pull requests**，保存。工作流声明 `contents: write` 和 `pull-requests: write`，只创建分支和 PR，不会批准或合并。
2. 北京时间每周一 09:17 计划运行，生成上周的 `weekly/YYYY-Www.md` 和 README 目录更新。GitHub 调度可能延迟。手动补刊：Actions → Behind the Code Weekly → Run workflow，选择默认分支并填写已结束的周，如 `2026-W49`。
3. 在 `weekly/YYYY-Www` 分支上编辑。逐题核对原始测试、语言版本、上下文、预期结果和许可，补充中文讲解。标题改动请同步到 README 的归档标记之间，每期一行。合并 PR 即发布。
4. 已发布或没有合适题目时不创建 PR。重跑不会覆盖已有审稿分支；若首次创建 PR 时缺少权限，修复设置后可重跑，或手动从已有分支发起 PR。

## 本地预览

需要 Python 3.11+，无需安装依赖或下载 LLVM。命令只写工作区，不提交或推送。

```sh
python3 -m unittest -v
python3 weekly.py                 # 上一个完整的北京时间自然周
python3 weekly.py --week 2026-W49 # 指定期次
git status --short
```

遇到 GitHub API 限额时，等待重置或通过环境变量 `GITHUB_TOKEN` 提供只读令牌。不要把令牌写进仓库。Actions 使用仓库自带令牌。

## 自动筛选范围

从 LLVM `main` 按北京时间周一零点到下周一零点（不含）的提交时间筛选，轮流检查以下三组：

- C++：`clang/test/{SemaTemplate,SemaCXX,CXX}`、`libcxx/test/std` 中的单行 `static_assert` 与预期诊断。
- C：`clang/test/Sema` 下 `.c` 文件中的行尾 `expected-error`。
- LLVM IR：`llvm/test/Transforms` 下 `.ll` 文件中新增的 `CHECK` 或 `CHECK-NEXT` 返回值检查，与附近的输入指令。

最多检查 25 个不同提交，选 5 题，每个提交至多 1 题。不保证每周都有三个方向。脚本只读取补丁，不执行上游代码。多行表达式、宏、自定义检查前缀和截断补丁可能造成漏选或误选，所以需要人工审稿。
