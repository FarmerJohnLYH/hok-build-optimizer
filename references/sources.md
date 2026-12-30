# 数据源、版本与 SOTA

优先级：客户端实际技能/商店/训练营 > 腾讯中国正式服更新公告 > 王者营地/腾讯公开图鉴 > 日期明确的社区整理 > 内容创作者实测。遇到冲突保留两个来源并记录选择依据。

## 数据接口（读取公开端点；拒绝绕过登录/访问限制）

- 腾讯英雄列表：https://pvp.qq.com/web201605/js/herolist.json
- 腾讯装备：https://pvp.qq.com/web201605/js/item.json
- 腾讯英雄详情：https://pvp.qq.com/web201605/herodetail/{id}.shtml
- 王者营地官方宝典：https://app.ingame.qq.com/pvp_proxy/zlkdatasys/zsbd_herolist/{id}.json
- 装备官方图鉴入口：https://pvp.qq.com/ingame/entrance/equip/equip_list.html
- 官方图鉴请求的公开数据：https://wuji-1254960240.file.myqcloud.com/smoba_weapon/pages/p1.json
- 官方资讯：https://pvp.qq.com/；也检索官方 TapTap/官方微博当天完整更新公告，而非只看标题。
- 萌娘百科等第三方可补技能系数，必须核对更新时间：不要将未证实的社区数据标记为官方实测。
- 实战：优先王者营地英雄榜/高分段国服及职业选手的最新分路出装；同时间同版本比较样本。注意出装胜率的幸存者偏差和经济偏差。

## 开源参考

- [wzry-atlas](https://github.com/yzfly/wzry-atlas)：周更静态站。读取 index.html 中 JSON DATA（不要执行网页 JS）；剥离内嵌图像。2026-12-28 版本实读 121 装备、140 英雄、564 技能条，含若干海外联动英雄；缺伏鹤、天衡剑，王维技能字段空，不能当 S46 全量快照。可能含旧技能文本。
- [wzry-build-sim](https://github.com/Yuki6722/wzry-build-sim)：2026-10-02 快照 115 装备、133 英雄、542 条技能，结构化属性、装备被动、官方推荐出装。官方字段未公开完整基础属性。路径 wzry-build-sim/data/wzry-data.js；仅解析 JSON，不执行 JS。
- [hok-quickref](https://github.com/chenzhanyi/hok-quickref)：2026-06-14 的备份文档，不能用于新赛季数值。

## 输入数据与质量

每条数据记录 source、retrieved_at、patch_date、status（official/observed/community/assumption/unknown）和英雄/装备稳定 ID；保存来源原始哈希。若官方 API 缺失容量、英雄数不符、技能缺字段、最新装备未出现，停止 verified 标记，使用 provisional + 说明；训练营截图核对。记录新增/移除/调整的实体和字段，差分合并而非覆盖原始快照。
主动检查所有候选装备同名唯一被动、冷却、百分比属性、近远程差异、唯一装备/专属/装备升级/装备数限制。查询开服后是否另有热修。
不把抓取到的腾讯原画、图标、完整技能/文本数据库放入公开仓库；在用户允许的本地缓存使用；公开仅提供自制代码、必要数值和引用。
