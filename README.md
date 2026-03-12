# 门店零售系统

一个基于 Python 标准库 + SQLite 的轻量门店零售系统，支持：

- 商品管理（新增、列表）
- 销售管理（录入销售、库存扣减）
- 经营看板（商品数、库存总量、销售笔数、销售额）

## 快速启动

```bash
python3 app.py
```

浏览器访问：`http://127.0.0.1:5000`

可通过 `http://127.0.0.1:5000/seed` 一键填充示例数据。

## 测试

```bash
python3 -m unittest discover -s tests
```
