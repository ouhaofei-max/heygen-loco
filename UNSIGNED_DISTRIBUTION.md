# 在未签名情况下分发 macOS App 的说明（供内部或测试使用）

注意：下面的方法仅用于内部测试或受信任的接收者。未签名应用绕过了 macOS 的部分安全检查，生产环境请使用 Developer ID 签名并进行 notarization。

步骤概览：

1. 解压并将 `gui_heygen.app` 放到本机任意位置（例如 `~/Applications` 或 `~/Downloads`）。
2. 在 Finder 中尝试右键 -> 打开（通常会出现“仍要打开”对话，允许一次性放行）。
3. 如果 Finder 无法放行，请打开终端并运行下列命令：

```bash
# 假设你当前在包含 gui_heygen.app 的目录
xattr -l ./gui_heygen.app
# 如果输出包含 com.apple.quarantine，则移除：
xattr -dr com.apple.quarantine ./gui_heygen.app
# 尝试打开
open ./gui_heygen.app
```

4. 如果机器为 Apple Silicon（`uname -m` 返回 `arm64`）而 app 为 `x86_64`，请安装 Rosetta：

```bash
/usr/sbin/softwareupdate --install-rosetta --agree-to-license
```

5. 若以上步骤都失败，请运行收集日志并提交给发布者：

```bash
./scripts/run_unsigned_app.sh /path/to/gui_heygen.app
# 或直接：
/path/to/gui_heygen.app/Contents/MacOS/gui_heygen 2>&1 | tee /tmp/gui_heygen_recipient.log
xattr -l /path/to/gui_heygen.app
spctl --assess --type execute -vv /path/to/gui_heygen.app
```

安全与合规提示

- 仅在你信任软件来源时才使用上面的绕过方法。
- 对外分发给非受信任用户时请务必使用 Developer ID 签名 + notarize 流程，参考苹果官方文档。
