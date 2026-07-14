"""生成示例 PDF 简历，便于本地联调。"""

from pathlib import Path

# 最小可用的多页文本 PDF（无需额外依赖）
CONTENT = r"""张三
电话：13800138000  邮箱：zhangsan@example.com
地址：上海市浦东新区
求职意向：Python 后端开发工程师
期望薪资：25k-35k
工作年限：4年

教育背景
上海交通大学  软件工程  本科

工作经历
2021-至今  某互联网公司  后端开发
负责订单与支付服务，使用 Python、FastAPI、MySQL、Redis、Docker。

项目经历
智能推荐系统：基于 NLP 与特征工程优化召回，提升 CTR。
高并发秒杀：Redis 缓存 + 异步队列，峰值 QPS 优化。

技能
Python / FastAPI / Django / MySQL / Redis / Docker / Linux / Git / 微服务
"""


def build_simple_pdf(text: str) -> bytes:
    """构造简单多页 PDF。"""
    lines = []
    for raw in text.strip().split("\n"):
        # PDF 文本对象里对非 ASCII 不太友好，转成有限可读演示内容
        lines.append(raw)

    # 使用 Helvetica 无法显示中文；改为嵌入一段 Latin 演示页 + 说明
    # 为兼容 pdfplumber 与中文，改用 reportlab 若可用，否则输出英文演示 PDF。
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont
        from reportlab.pdfgen import canvas
        import io

        buf = io.BytesIO()
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        c = canvas.Canvas(buf, pagesize=A4)
        width, height = A4
        y = height - 50
        c.setFont("STSong-Light", 12)
        for i, line in enumerate(lines):
            if y < 60:
                c.showPage()
                c.setFont("STSong-Light", 12)
                y = height - 50
            c.drawString(50, y, line)
            y -= 20
            if i == len(lines) // 2:
                c.showPage()
                c.setFont("STSong-Light", 12)
                y = height - 50
        c.save()
        return buf.getvalue()
    except Exception:
        # 英文回退 PDF（保证无依赖可用）
        page1 = (
            "BT /F1 12 Tf 50 750 Td "
            "(Zhang San) Tj 0 -20 Td "
            "(Phone: 13800138000) Tj 0 -20 Td "
            "(Email: zhangsan@example.com) Tj 0 -20 Td "
            "(Address: Shanghai) Tj 0 -20 Td "
            "(Intention: Python Backend Engineer) Tj 0 -20 Td "
            "(Expected Salary: 25k-35k) Tj 0 -20 Td "
            "(Work Years: 4 years) TJ ET"
        )
        page2 = (
            "BT /F1 12 Tf 50 750 Td "
            "(Education: Bachelor Software Engineering) Tj 0 -20 Td "
            "(Skills: Python FastAPI Django MySQL Redis Docker Linux Git) Tj 0 -20 Td "
            "(Project: NLP recommender and high concurrency seckill) TJ ET"
        )

        def obj(n: int, body: str) -> str:
            return f"{n} 0 obj\n{body}\nendobj\n"

        objects = []
        objects.append(obj(1, "<< /Type /Catalog /Pages 2 0 R >>"))
        objects.append(obj(2, "<< /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >>"))
        objects.append(
            obj(
                3,
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                "/Contents 5 0 R /Resources << /Font << /F1 7 0 R >> >> >>",
            )
        )
        objects.append(
            obj(
                4,
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                "/Contents 6 0 R /Resources << /Font << /F1 7 0 R >> >> >>",
            )
        )
        objects.append(obj(5, f"<< /Length {len(page1)} >>\nstream\n{page1}\nendstream"))
        objects.append(obj(6, f"<< /Length {len(page2)} >>\nstream\n{page2}\nendstream"))
        objects.append(obj(7, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))

        out = ["%PDF-1.4\n"]
        offsets = [0]
        for o in objects:
            offsets.append(sum(len(x.encode("latin-1")) for x in out))
            out.append(o)
        xref_pos = sum(len(x.encode("latin-1")) for x in out)
        out.append(f"xref\n0 {len(objects) + 1}\n")
        out.append("0000000000 65535 f \n")
        for off in offsets[1:]:
            out.append(f"{off:010d} 00000 n \n")
        out.append(
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        )
        return "".join(out).encode("latin-1")


def main() -> None:
    out = Path(__file__).resolve().parent / "sample_resume.pdf"
    out.write_bytes(build_simple_pdf(CONTENT))
    print(f"written: {out}")


if __name__ == "__main__":
    main()
