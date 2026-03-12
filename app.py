from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from store.service import (
    add_product,
    bootstrap,
    dashboard_stats,
    list_products,
    record_sale,
    recent_sales,
)

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "retail.db"
STATIC_PATH = ROOT / "static" / "style.css"


def html_page(title: str, body: str) -> str:
    nav = """
    <header>
      <h1>门店零售系统</h1>
      <nav>
        <a href='/'>首页</a>
        <a href='/products'>商品管理</a>
        <a href='/sales'>销售管理</a>
        <a href='/seed'>填充示例数据</a>
      </nav>
    </header>
    """
    return f"""<!doctype html>
<html lang='zh-CN'>
  <head>
    <meta charset='UTF-8'/>
    <meta name='viewport' content='width=device-width, initial-scale=1.0'/>
    <title>{title}</title>
    <link rel='stylesheet' href='/static/style.css'/>
  </head>
  <body>
    {nav}
    <main>{body}</main>
  </body>
</html>"""


class RetailHandler(BaseHTTPRequestHandler):
    def _send_html(self, html: str, status: int = HTTPStatus.OK) -> None:
        data = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _redirect(self, to: str) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", to)
        self.end_headers()

    def _post_data(self) -> dict[str, str]:
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8")
        parsed = parse_qs(body)
        return {k: v[0] for k, v in parsed.items()}

    def do_GET(self) -> None:  # noqa: N802
        bootstrap(DB_PATH)
        if self.path == "/":
            return self._send_html(self._index())
        if self.path == "/products":
            return self._send_html(self._products())
        if self.path == "/sales":
            return self._send_html(self._sales())
        if self.path == "/seed":
            return self._seed()
        if self.path == "/static/style.css":
            return self._style()
        self._send_html(html_page("404", "<h2>页面不存在</h2>"), status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        bootstrap(DB_PATH)
        if self.path == "/products":
            data = self._post_data()
            name = data.get("name", "").strip()
            category = data.get("category", "").strip()
            price = float(data.get("price", "0") or 0)
            stock = int(data.get("stock", "0") or 0)
            message = "请输入合法的商品信息"
            if name and category and price >= 0 and stock >= 0:
                add_product(DB_PATH, name, category, price, stock)
                message = "商品创建成功"
            return self._send_html(self._products(message))

        if self.path == "/sales":
            data = self._post_data()
            product_id = int(data.get("product_id", "0") or 0)
            quantity = int(data.get("quantity", "0") or 0)
            ok, msg = record_sale(DB_PATH, product_id, quantity)
            return self._send_html(self._sales(msg if ok else f"失败：{msg}"))

        self._send_html(html_page("404", "<h2>页面不存在</h2>"), status=HTTPStatus.NOT_FOUND)

    def _index(self) -> str:
        stats = dashboard_stats(DB_PATH)
        sales = recent_sales(DB_PATH, limit=8)
        rows = "".join(
            f"<tr><td>{r['id']}</td><td>{r['product_name']}</td><td>{r['quantity']}</td>"
            f"<td>¥{r['total_amount']:.2f}</td><td>{r['sold_at']}</td></tr>"
            for r in sales
        )
        if not rows:
            rows = "<tr><td colspan='5'>暂无销售记录</td></tr>"
        body = f"""
        <section class='grid'>
          <article class='card'><h3>商品数量</h3><p>{stats['product_count']}</p></article>
          <article class='card'><h3>库存总量</h3><p>{stats['inventory_count']}</p></article>
          <article class='card'><h3>销售笔数</h3><p>{stats['sales_count']}</p></article>
          <article class='card'><h3>销售额</h3><p>¥{stats['revenue']:.2f}</p></article>
        </section>
        <section>
          <h2>最近销售记录</h2>
          <table><thead><tr><th>ID</th><th>商品</th><th>数量</th><th>金额</th><th>时间</th></tr></thead><tbody>{rows}</tbody></table>
        </section>
        """
        return html_page("首页 - 门店零售系统", body)

    def _products(self, message: str = "") -> str:
        products = list_products(DB_PATH)
        rows = "".join(
            f"<tr><td>{p['id']}</td><td>{p['name']}</td><td>{p['category']}</td><td>¥{p['price']:.2f}</td><td>{p['stock']}</td></tr>"
            for p in products
        )
        if not rows:
            rows = "<tr><td colspan='5'>暂无商品，请先添加</td></tr>"
        body = f"""
        <section class='panel'>
          <h2>新增商品</h2>
          <p class='message'>{message}</p>
          <form method='post' class='form-row'>
            <input name='name' placeholder='商品名称' required />
            <input name='category' placeholder='分类' required />
            <input type='number' name='price' min='0' step='0.01' placeholder='价格' required />
            <input type='number' name='stock' min='0' placeholder='库存' required />
            <button type='submit'>添加</button>
          </form>
        </section>
        <section>
          <h2>商品列表</h2>
          <table><thead><tr><th>ID</th><th>商品</th><th>分类</th><th>价格</th><th>库存</th></tr></thead><tbody>{rows}</tbody></table>
        </section>
        """
        return html_page("商品管理 - 门店零售系统", body)

    def _sales(self, message: str = "") -> str:
        products = list_products(DB_PATH)
        options = "".join(
            f"<option value='{p['id']}'>{p['name']}（库存 {p['stock']}）</option>" for p in products
        )
        sales = recent_sales(DB_PATH)
        rows = "".join(
            f"<tr><td>{r['id']}</td><td>{r['product_name']}</td><td>{r['quantity']}</td><td>¥{r['total_amount']:.2f}</td><td>{r['sold_at']}</td></tr>"
            for r in sales
        )
        if not rows:
            rows = "<tr><td colspan='5'>暂无销售数据</td></tr>"
        body = f"""
        <section class='panel'>
          <h2>录入销售</h2>
          <p class='message'>{message}</p>
          <form method='post' class='form-row'>
            <select name='product_id' required>
              <option value=''>选择商品</option>{options}
            </select>
            <input type='number' name='quantity' min='1' placeholder='销售数量' required />
            <button type='submit'>确认销售</button>
          </form>
        </section>
        <section>
          <h2>销售流水</h2>
          <table><thead><tr><th>ID</th><th>商品</th><th>数量</th><th>金额</th><th>时间</th></tr></thead><tbody>{rows}</tbody></table>
        </section>
        """
        return html_page("销售管理 - 门店零售系统", body)

    def _seed(self) -> None:
        if not list_products(DB_PATH):
            add_product(DB_PATH, "矿泉水", "饮料", 2.5, 120)
            add_product(DB_PATH, "薯片", "零食", 6.0, 80)
            add_product(DB_PATH, "纸巾", "日用品", 8.5, 50)
        self._redirect("/products")

    def _style(self) -> None:
        css = STATIC_PATH.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/css; charset=utf-8")
        self.send_header("Content-Length", str(len(css)))
        self.end_headers()
        self.wfile.write(css)


def run() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", 5000), RetailHandler)
    print("Server running on http://127.0.0.1:5000")
    server.serve_forever()


if __name__ == "__main__":
    run()
