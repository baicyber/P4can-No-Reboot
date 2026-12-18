# P4can-No-Reboot

**[English](README.en.md) · [Français](README.fr.md)**

## 免责声明

> [!CAUTION]
> **固件涉及车辆 CAN 通信和行车安全，仅供交流学习，请自行评估使用风险并为自己行为负责，作者无偿发布，不承担任何后果。**

> [!NOTE]
> 所有源码已开放给上游最新版，需要源码去上游拿就好了 [P4can-universal-unlock](https://github.com/06066060606060/P4can-universal-unlock) 仅做过小范围实车测试，请自行评估风险。TLSSC 免重启的最小修复仍见 [upstream PR #15](https://github.com/06066060606060/P4can-universal-unlock/pull/15)。

---

**样本更新: 目前所有内测已确定解决重启，收到11个样本和视频（明显解决上电重启问题，但仍有部分概率重启，尤其是USB供电和300.12系统）**

> 修好一件小事：**开了「被封车辆 + TLSSC 恢复」之后，车机不用每轮上电都自动重启一次了。**

## 最新版更新（v3.29.3）

**iOS App 蓝牙控制**：iPhone 可通过蓝牙直连 P4-CAN，无需 Wi-Fi 或 F50 网关。仅使用蓝牙时可关闭 Wi-Fi 热点，以减少板子发热。IPA 安装前需要自行签名。

---

## 它修复了什么

### 现象

「被封车辆 + TLSSC 恢复」开着时，**每轮上电都要自动重启一次车机**才有 TLSSC。

### 根因

TLSSC 恢复只做 `0x331` 的读-改-重发：**车发一帧，我们改一帧**。
而车机只在**自己启动时读一次** DAS 配置并锁存 —— 那一刻总线上要是还没有被改过的
`0x331`，车机就锁存「封禁」，得自动重启车机才重读。上游 Flipper 项目文档也把它直接标成
"Triggers MCU reboot"。

### 做法

把这个动作**提前到车机读配置之前**：

| 步骤 | 做法 |
|---|---|
| 缓存 | 把补丁后的 `0x331` 载荷存进 NVS（每个上电周期最多写一次，护 flash） |
| 补发 | 每次上电 CAN B 就绪后开 60 s 窗口，以 10 Hz 补发缓存帧，不等车先发 |
| 让位 | 车自己开始发 `0x331`（2 s 内有新鲜帧）就立刻停手，回到读-改-重发 |
| 收尾 | 窗口到期或补到 600 帧彻底停手，不会无限期造帧 |

只在「被封车辆」+「TLSSC 恢复」**都开着**时才动作；没有缓存帧（第一次用）就什么都不发；
走 CAN B，过与其它注入相同的 TX 屏障 / 管理员挂起 / USB 被动 / epoch 检查。

后续还修了一处：补发计数里偶发的「失败 1」不是帧发不出去，而是抢 TX 屏障锁时撞上
爆闪 / AP 注入返回 `ESP_ERR_TIMEOUT`，被误记成失败。现在单列为「让位」，不计失败、
下个周期自动重试；错误读数也从 `int8_t` 改 `int16_t`，不会再截断。

### 怎么验证

页面「更多功能 → TLSSC」开关下方的状态行分五种：关闭 / 缺前提 / 待首帧 / 车在自己发 / 补发 N 帧。
接口 `status.eapNr` 给可读字段：`enabled` / `prereq` / `cacheValid` / `cacheHex` /
`stockRx` / `replayOk` / `replayFail` / `burst` / `lastErr`。

**能保证什么：** 只要本机 CAN 比车机读配置先上线，车机读到的就是 `SELF_DRIVING` 的
`0x331`，不用自动重启；即使车机晚读，缓存帧也会在窗口内一直挂在总线上。

**不能保证什么：** 如果这辆车的 `0x331` 是周期性常发（本机会让位，改走读-改-重发），
而车机又在本机 CAN 上线之前就读完了配置，那一次仍然需要自动重启一次车机 ——
这是总线时序决定的，软件补不回来。以 `stockRx` / `replayOk` / `cacheHex` 三个读数判定。

---

## 下载

**最新版（推荐）** 在 [Releases 页面](https://github.com/baicyber/P4can-No-Reboot/releases/latest) 下载

> [!WARNING]
> **微雪ESP32-P4-C6专用**（不同版本不可通刷，其他设备请自己移植）。
> 
> **32M和16M版本** —— 分区表 不匹配， 烧进去连 bootloader 都起不来，只能用 USB 重新救回来，确认好自己的对应版本。

---

## 致谢

**上游源头**  [P4can-universal-unlock](https://github.com/06066060606060/P4can-universal-unlock)

---

## 安全与合规

这是给**封闭场地调试**用的工具。改动车身行为（灯光爆闪、免打扰抑制、
驾驶员监控抑制等）在公共道路上可能违法，也可能让车辆进入不符合型式认证的状态。

- 一切后果自负，作者不承担任何责任
- 不要在公共道路使用影响灯光、喇叭、限速识别的功能
- 刷机前确认你有办法救砖（完整包 + USB 线）

与特斯拉公司无任何关联。特斯拉、Model 3/Y 等商标归其所有者。
固件基线的版权与条款见 [NOTICE](NOTICE)，本项目新增部分的授权见 [LICENSE](LICENSE)。

---

## ☕ 赞助

> 本项目免费开源。如果它确实帮到了你，欢迎赞助作者一些token，助力后续更新~

<table>
  <tr>
    <td align="center"><img src="docs/sponsor/web_alipay.jpg" width="220" alt="支付宝收款码"><br><sub><b>支付宝</b></sub></td>
    <td align="center"><img src="docs/sponsor/wechat_reward_qr.jpg" width="220" alt="微信赞赏码"><br><sub><b>微信赞赏</b></sub></td>
  </tr>
</table>

## 📮 联系作者

> 问题反馈，更多项目。

<table>
  <tr>
    <td align="center"><img src="docs/sponsor/web_douyin.jpg" width="220" alt="抖音二维码"><br><sub><b>抖音 · @耶基大学懂事长</b><br>抖音号 <code>yejiuni</code></sub></td>
  </tr>
</table>

---

[English](README.en.md) · [Français](README.fr.md)
