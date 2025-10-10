# 贡献指南

感谢你的贡献！为保持仓库安全与易维护，请注意以下规则。

## 启用本地 git hooks（建议）

仓库提供了一个 pre-push 钩子：当系统安装了 `gitleaks` 时会优先使用它进行扫描；若未安装则回退到保守的 grep 检查以拦截明显的密钥字符串。请在本地启用：

```bash
# 在每次 clone 后运行一次
make install-hooks
```

或直接运行安装脚本：

```bash
bash scripts/setup_hooks.sh
```

## 在本地运行检查

- 运行 `make install-hooks` 启用 hooks。
- 运行 `bash scripts/prepush_check.sh` 手动测试 pre-push 检查。
- 运行 `bash scripts/make_clean_release.sh` 生成已净化的发布 zip。

## Pull Request 检查清单

在打开 PR 时，请确保：

- [ ] 我在本地运行了 `make install-hooks` 并验证预推送检查通过。
- [ ] 本次变更不包含密钥或凭证。
- [ ] 已在必要时更新文档/测试。

CI 会在 PR 上运行 `gitleaks` 扫描以防止敏感信息提交；若 CI 因误报失败，请在 PR 下留言并 @ 维护者，我们会人工复核该发现。
