from pathlib import Path
from datetime import datetime
import re
import mistune
# mistune 3.x：插件从各自子模块导入；fenced_code 已内置无需插件
from mistune.plugins.table import table as plugin_table
from models import FileItem, TaskResult

# 导入新的输出格式生成器
try:
    from output.pdf_generator import PDFGenerator
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from output.docx_generator import DOCXGenerator
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False

try:
    from output.json_generator import JSONGenerator
    JSON_AVAILABLE = True
except ImportError:
    JSON_AVAILABLE = False


class HTMLMathJaxGenerator:
    """HTML+MathJax格式生成器"""
    
    def __init__(self):
        self.template = self._load_template()
    
    def _load_template(self):
        """加载HTML模板"""
        template = (
            "<!DOCTYPE html>\n"
            "<html lang=\"zh-CN\">\n"
            "<head>\n"
            "    <meta charset=\"UTF-8\">\n"
            "    <meta http-equiv=\"Content-Type\" content=\"text/html; charset=utf-8\">\n"
            "    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
            "    <meta http-equiv=\"X-UA-Compatible\" content=\"IE=edge\">\n"
            "    <title>{{ title }}</title>\n"
            "    <script>\n"
            "        MathJax = {\n"
            "            tex: {\n"
            "                inlineMath: [['$', '$'], ['\\\\(', '\\\\)']],\n"
            "                displayMath: [['$$', '$$'], ['\\\\[', '\\\\]']],\n"
            "                processEscapes: true,\n"
            "                packages: {'[+]': ['amsmath', 'amssymb', 'cancel', 'braket']}\n"
            "            },\n"
            "            svg: {\n"
            "                fontCache: 'global'\n"
            "            },\n"
            "            options: {\n"
            "                renderActions: {\n"
            "                    findScript: [10, doc => {\n"
            "                        for (const node of document.querySelectorAll('script[type=\"math/tex\"]')) {\n"
            "                            const display = !!node.getAttribute('display');\n"
            "                            const math = new doc.options.MathItem(node.textContent, doc.inputJax[0], display);\n"
            "                            const text = document.createTextNode('');\n"
            "                            node.parentNode.replaceChild(text, node);\n"
            "                            math.start = {node: text, delim: '', n: 0};\n"
            "                            math.end = {node: text, delim: '', n: 0};\n"
            "                            doc.math.push(math);\n"
            "                        }\n"
            "                    }, 'PreProcess')\n"
            "                }\n"
            "            }\n"
            "        };\n"
            "    </script>\n"
            "    <script id=\"MathJax-script\" async src=\"https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js\"></script>\n"
            "    <script src=\"https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js\"></script>\n"
            "    <script>mermaid.initialize({ startOnLoad: true, theme: 'default' });</script>\n"
            "    <style>{{ css }}</style>\n"
            "</head>\n"
            "<body>\n"
            "    <div class=\"container\">\n"
            "        <header class=\"header\">\n"
            "            <h1>📚 {{ title }}</h1>\n"
            "            <p class=\"metadata\">{{ metadata }}</p>\n"
            "        </header>\n"
            "        <nav class=\"navigation\">\n"
            "            <h2>📋 目录导航</h2>\n"
            "            {{ navigation }}\n"
            "        </nav>\n"
            "        <main class=\"content\">\n"
            "            {{ content }}\n"
            "        </main>\n"
            "        <footer class=\"footer\"><p>由文档智能总结系统生成 | {{ timestamp }}</p></footer>\n"
            "    </div>\n"
            "</body>\n"
            "</html>"
        )
        return template
    
    def _get_css(self):
        """获取CSS"""
        css = (
            "        * { margin: 0; padding: 0; box-sizing: border-box; }\n"
            "        body {\n"
            "            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans SC', sans-serif;\n"
            "            line-height: 1.8; color: #333;\n"
            "            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);\n"
            "            padding: 20px; min-height: 100vh;\n"
            "        }\n"
            "        .container {\n"
            "            max-width: 1000px; margin: 0 auto;\n"
            "            background: white; border-radius: 16px;\n"
            "            box-shadow: 0 20px 60px rgba(0,0,0,0.3); overflow: hidden;\n"
            "        }\n"
            "        .header {\n"
            "            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);\n"
            "            color: white; padding: 40px 30px; text-align: center;\n"
            "        }\n"
            "        .header h1 { font-size: 2.5em; margin-bottom: 10px; }\n"
            "        .metadata { font-size: 1em; opacity: 0.9; }\n"
            "        .navigation {\n"
            "            background: #f8f9fa; padding: 20px 30px;\n"
            "            border-bottom: 1px solid #e9ecef;\n"
            "        }\n"
            "        .navigation h2 { color: #495057; margin-bottom: 15px; font-size: 1.3em; }\n"
            "        .navigation ul { list-style: none; display: flex; flex-wrap: wrap; gap: 10px; }\n"
            "        .navigation a {\n"
            "            display: inline-block; padding: 8px 16px;\n"
            "            background: #e9ecef; border-radius: 20px;\n"
            "            color: #495057; text-decoration: none;\n"
            "            transition: all 0.3s;\n"
            "        }\n"
            "        .navigation a:hover { background: #667eea; color: white; transform: translateY(-2px); }\n"
            "        .content { padding: 40px 30px; }\n"
            "        .document-section {\n"
            "            margin-bottom: 40px; padding-bottom: 40px;\n"
            "            border-bottom: 2px solid #e9ecef;\n"
            "        }\n"
            "        .document-section:last-child { border-bottom: none; }\n"
            "        .document-title {\n"
            "            font-size: 1.8em; color: #212529; margin-bottom: 20px;\n"
            "            padding-bottom: 10px; border-bottom: 3px solid #667eea;\n"
            "            display: inline-block;\n"
            "        }\n"
            "        .document-meta {\n"
            "            background: #f8f9fa; padding: 15px; border-radius: 8px;\n"
            "            margin-bottom: 20px; font-size: 0.95em; color: #6c757d;\n"
            "        }\n"
            "        .document-meta span { display: inline-block; margin-right: 20px; }\n"
            "        .back-to-nav { text-align: center; margin-top: 30px; }\n"
            "        .back-to-nav-btn {\n"
            "            display: inline-block; padding: 12px 32px;\n"
            "            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);\n"
            "            color: white; text-decoration: none; border-radius: 25px;\n"
            "            font-weight: 600; font-size: 1em; transition: all 0.3s;\n"
            "            box-shadow: 0 4px 12px rgba(102,126,234,0.3);\n"
            "        }\n"
            "        .back-to-nav-btn:hover {\n"
            "            transform: translateY(-2px);\n"
            "            box-shadow: 0 6px 16px rgba(102,126,234,0.4);\n"
            "        }\n"
            "        .summary-content h1 { font-size: 2em; margin-top: 20px; margin-bottom: 15px; color: #212529; }\n"
            "        .summary-content h2 { font-size: 1.6em; margin-top: 20px; margin-bottom: 12px; color: #333; }\n"
            "        .summary-content h3 { font-size: 1.3em; margin-top: 18px; margin-bottom: 10px; color: #444; }\n"
            "        .summary-content p { margin-bottom: 12px; }\n"
            "        .summary-content ul { margin-left: 25px; margin-bottom: 15px; list-style: disc; }\n"
            "        .summary-content li { margin-bottom: 8px; }\n"
            "        .summary-content hr { border: 0; height: 2px; background: #e9ecef; margin: 25px 0; }\n"
            "        .summary-content strong { font-weight: 700; color: #212529; }\n"
            "        @media (max-width: 768px) {\n"
            "            body { padding: 10px; }\n"
            "            .header { padding: 30px 20px; }\n"
            "            .header h1 { font-size: 1.8em; }\n"
            "            .content { padding: 20px; }\n"
            "            .navigation ul { flex-direction: column; }\n"
            "            .navigation a { width: 100%; text-align: center; }\n"
            "        }\n"
            "        .footer {\n"
            "            background: #f8f9fa; padding: 20px;\n"
            "            text-align: center; color: #6c757d;\n"
            "            font-size: 0.9em;\n"
            "        }\n"
            "        /* MathJax公式样式优化 */\n"
            "        .mjx-chtml {\n"
            "            font-size: 1.1em !important;\n"
            "        }\n"
            "        .mjx-container {\n"
            "            overflow-x: auto;\n"
            "            overflow-y: hidden;\n"
            "            padding: 5px 0;\n"
            "        }\n"
            "        .math-display {\n"
            "            display: block;\n"
            "            margin: 15px 0;\n"
            "            text-align: center;\n"
            "        }\n"
            "        .math-inline {\n"
            "            display: inline;\n"
            "        }\n"
            "        /* 公式加载提示 */\n"
            "        .math-loading {\n"
            "            color: #667eea;\n"
            "            font-style: italic;\n"
            "        }\n"
        )
        return css
    
    def _safe_text(self, text):
        """安全处理文本"""
        if not text:
            return ""
        try:
            if isinstance(text, bytes):
                text = text.decode('utf-8', errors='replace')
            elif not isinstance(text, str):
                text = str(text)
        except:
            text = str(text)
        return text
    
    def _protect_formulas(self, markdown_text):
        """
        在 Markdown 渲染前提取并保护 LaTeX 公式，避免被 HTML 转义或 mistune 误解析。
        返回 (protected_text, formulas) 元组。
        formulas[i] 为原始公式字符串（含定界符），protected_text 中对应 {{FORMULA_N}} 占位符。
        """
        if not markdown_text:
            return "", []

        formulas = []

        def protect_display(match):
            formulas.append(match.group(0))          # 保留 $$...$$
            return f"{{{{FORMULA_{len(formulas)-1}}}}}"

        def protect_inline(match):
            formulas.append(match.group(0))          # 保留 $...$
            return f"{{{{FORMULA_{len(formulas)-1}}}}}"

        # 先处理块级公式（避免与行内公式冲突）
        text = re.sub(r'\$\$(.*?)\$\$', protect_display, markdown_text, flags=re.DOTALL)
        # 再处理行内公式（此时 $$...$$ 已被占位符替代，剩余 $ 均为行内公式）
        text = re.sub(r'\$(.*?)\$', protect_inline, text)
        return text, formulas

    def _restore_formulas(self, html, formulas):
        """将占位符还原为原始 LaTeX 公式，确保 MathJax 能正确识别。"""
        for i, formula in enumerate(formulas):
            html = html.replace(f"{{{{FORMULA_{i}}}}}", formula)
        return html

    def _protect_html_tags(self, markdown_text):
        """
        在 Markdown 渲染前保护常见的 HTML 标签，避免被 mistune 的 escape=True 转义。
        返回 (protected_text, html_tags) 元组。
        html_tags[i] 为原始 HTML 标签字符串，protected_text 中对应 %%HTMLTAG_I%% 占位符。
        只保护白名单内的标签：<br>, <br/>, <code>...</code> 等安全标签。
        """
        if not markdown_text:
            return "", []

        html_tags = []
        # 保护 <br> 和 <br/>（最常见的需求：表格单元格内换行）
        def protect_br(match):
            html_tags.append(match.group(0))
            return f"%%HTMLTAG_{len(html_tags)-1}%%"
        text = re.sub(r'<br\s*/?>', protect_br, markdown_text)

        # 如需保护其他 HTML 标签（如 <span>、<div> 等），在此扩展
        return text, html_tags

    def _restore_html_tags(self, html, html_tags):
        """将占位符还原为原始 HTML 标签。"""
        for i, tag in enumerate(html_tags):
            html = html.replace(f"%%HTMLTAG_{i}%%", tag)
        return html

    def _markdown_to_html(self, markdown_text):
        """
        使用 mistune 将 Markdown 转换为 HTML，并在转换前后保护 LaTeX 公式和 HTML 标签。
        支持：标题、列表、表格、围栏代码块、加粗、公式、<br> 换行等。
        """
        if not markdown_text:
            return ""

        # ① 保护公式（避免被转义或误解析）
        protected_text, formulas = self._protect_formulas(markdown_text)

        # ② 保护 HTML 标签（如 <br>，避免被 mistune escape=True 转义）
        protected_text, html_tags = self._protect_html_tags(protected_text)

        # ③ 用 mistune 渲染（启用表格插件）
        md = mistune.create_markdown(
            escape=True,           # 转义危险字符，但白名单 HTML 标签已提前保护
            plugins=[plugin_table]  # fenced_code 在 mistune 3.x 中已内置
        )
        html = md(protected_text)

        # ④ 还原 HTML 标签占位符
        html = self._restore_html_tags(html, html_tags)

        # ⑤ 还原公式占位符
        html = self._restore_formulas(html, formulas)

        # ⑥ HTML 标签完整性检查与修复（防止 LLM 输出被截断导致标签未闭合）
        html = self._fix_unclosed_html_tags(html)

        return html

    def _fix_unclosed_html_tags(self, html: str) -> str:
        """
        HTML 标签完整性检查与修复。
        防止 LLM 输出被 token 限制截断，导致 <ul>/<li>/<p>/<div> 等标签未闭合。
        """
        if not html:
            return html

        import re

        # 栈式检查：记录已打开但未关闭的标签
        # 匹配开始标签（不含自闭合标签如 <br/>, <img/>, <hr/> 等）
        SELF_CLOSING_TAGS = {'br', 'hr', 'img', 'input', 'meta', 'link', 'area', 'base', 'col', 'embed', 'source', 'track', 'wbr'}

        # 用正则找出所有开始标签和结束标签，模拟栈
        stack = []
        # 匹配标签：开始标签 <tag ...> 或结束标签 </tag>
        tag_pattern = re.compile(r'<(/?)(\w+)[^>]*?(/?)>')

        for match in tag_pattern.finditer(html):
            is_closing = match.group(1) == '/'
            tag_name = match.group(2).lower()
            is_self_closing = match.group(3) == '/'

            if is_self_closing or tag_name in SELF_CLOSING_TAGS:
                continue
            if is_closing:
                # 结束标签：与栈顶匹配则弹出
                if stack and stack[-1] == tag_name:
                    stack.pop()
                elif tag_name in stack:
                    # 如果栈里有但不连续，先关闭中间的标签（容错）
                    while stack and stack[-1] != tag_name:
                        stack.pop()
                    if stack:
                        stack.pop()
            else:
                # 开始标签：入栈
                stack.append(tag_name)

        # 按逆序闭合未关闭的标签
        closure_map = {
            'ul': '</ul>', 'ol': '</ol>', 'li': '</li>',
            'p': '</p>', 'div': '</div>', 'span': '</span>',
            'table': '</table>', 'tr': '</tr>', 'td': '</td>', 'th': '</th>',
            'thead': '</thead>', 'tbody': '</tbody>',
            'strong': '</strong>', 'em': '</em>',
            'h1': '</h1>', 'h2': '</h2>', 'h3': '</h3>', 'h4': '</h4>',
            'blockquote': '</blockquote>', 'code': '</code>', 'pre': '</pre>',
        }
        for tag in reversed(stack):
            clos = closure_map.get(tag)
            if clos:
                html += clos
            else:
                html += f'</{tag}>'

        return html
    
    def generate_document(self, processed_files, task_result, output_path, title="文档汇总总结"):
        """生成HTML文档"""
        
        safe_title = self._safe_text(title)
        
        navigation_html = "<ul>"
        for idx, file in enumerate(processed_files, 1):
            safe_name = self._safe_text(file.path.name)
            navigation_html += f"<li><a href=\"#doc-{idx}\">📄 {idx}. {safe_name}</a></li>"
        navigation_html += "</ul>"
        
        content_html = ""
        for idx, file in enumerate(processed_files, 1):
            status_icon = "✅" if file.status.value == "已完成" else "❌" if file.status.value == "失败" else "⏭️"
            safe_filename = self._safe_text(file.path.name)
            safe_filetype = self._safe_text(file.file_type.value.upper())
            safe_parent = self._safe_text(str(file.path.parent))
            
            content_html += f"""
            <section id="doc-{idx}" class="document-section">
                <h2 class="document-title">{status_icon} {safe_filename}</h2>
                <div class="document-meta">
                    <span>📁 {safe_filetype}</span>
                    <span>📊 {file.token_usage or 0} Tokens</span>
                    <span>📍 {safe_parent}</span>
                </div>
            """
            
            if file.summary:
                formatted_content = self._markdown_to_html(file.summary)
                content_html += f'<div class="summary-content">{formatted_content}</div>'
            elif file.error_message:
                safe_error = self._safe_text(file.error_message)
                content_html += f'<p style="color: #dc2626; background: #fef2f2; padding: 15px; border-radius: 8px;">❌ {safe_error}</p>'
            
            content_html += f"""
                <div class="back-to-nav">
                    <a href="#" class="back-to-nav-btn" onclick="document.querySelector('.navigation').scrollIntoView({{ behavior: 'smooth', block: 'start' }}); return false;">
                        🔝 返回目录
                    </a>
                </div>
            """
            content_html += "</section>"
        
        metadata = f"总文件数: {task_result.total_files} | 成功: {task_result.success_count} | Token消耗: {task_result.total_tokens} | 耗时: {task_result.total_time:.2f}秒"
        
        html_content = self.template
        html_content = html_content.replace('{{ title }}', safe_title)
        html_content = html_content.replace('{{ metadata }}', metadata)
        html_content = html_content.replace('{{ timestamp }}', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        html_content = html_content.replace('{{ css }}', self._get_css())
        html_content = html_content.replace('{{ navigation }}', navigation_html)
        html_content = html_content.replace('{{ content }}', content_html)
        
        # HTML文件使用普通UTF-8（无需BOM），依靠meta标签声明编码
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path


class MarkdownGenerator:
    """Markdown格式生成器"""
    
    def generate_document(self, processed_files, task_result, output_path, title="文档汇总总结"):
        
        def safe_text(text):
            if not text:
                return ""
            try:
                if isinstance(text, bytes):
                    text = text.decode('utf-8', errors='replace')
                elif not isinstance(text, str):
                    text = str(text)
                return text
            except:
                return str(text)
        
        with open(output_path, 'w', encoding='utf-8-sig') as f:
            f.write(f"# 📚 {safe_text(title)}\n\n")
            f.write(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**总文件数**: {task_result.total_files}\n")
            f.write(f"**成功处理**: {task_result.success_count}\n")
            f.write(f"**Token消耗**: {task_result.total_tokens}\n")
            f.write(f"**总耗时**: {task_result.total_time:.2f}秒\n\n")
            f.write("---\n\n")
            
            f.write("## 📋 目录导航\n\n")
            for idx, file in enumerate(processed_files, 1):
                safe_name = safe_text(file.path.name)
                anchor_name = f"{idx}-{safe_name.replace(' ', '-')}"
                f.write(f"{idx}. [{safe_name}](#{anchor_name})\n")
            f.write("\n---\n\n")
            
            for idx, file in enumerate(processed_files, 1):
                status_icon = "✅" if file.status.value == "已完成" else "❌" if file.status.value == "失败" else "⏭️"
                safe_name = safe_text(file.path.name)
                anchor_name = f"{idx}-{safe_name.replace(' ', '-')}"
                
                f.write(f"## {status_icon} {idx}. {safe_name} &lt;a name=\"{anchor_name}\"&gt;&lt;/a&gt;\n\n")
                f.write(f"**类型**: {safe_text(file.file_type.value.upper())}\n")
                f.write(f"**路径**: {safe_text(str(file.path.parent))}\n\n")
                
                if file.summary:
                    f.write(f"{safe_text(file.summary)}\n\n")
                elif file.error_message:
                    f.write(f"**错误**: {safe_text(file.error_message)}\n\n")
                
                f.write(f"[🔝 返回目录](#📋-目录导航)\n\n")
                f.write("---\n\n")
        
        return output_path


class TXTGenerator:
    """纯文本格式生成器"""
    
    def generate_document(self, processed_files, task_result, output_path, title="文档汇总总结"):
        
        def safe_text(text):
            if not text:
                return ""
            try:
                if isinstance(text, bytes):
                    text = text.decode('utf-8', errors='replace')
                elif not isinstance(text, str):
                    text = str(text)
                return text
            except:
                return str(text)
        
        with open(output_path, 'w', encoding='utf-8-sig') as f:
            f.write(f"{'='*60}\n")
            f.write(f"📚 {safe_text(title)}\n")
            f.write(f"{'='*60}\n\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总文件数: {task_result.total_files}\n")
            f.write(f"成功处理: {task_result.success_count}\n")
            f.write(f"Token消耗: {task_result.total_tokens}\n")
            f.write(f"总耗时: {task_result.total_time:.2f}秒\n")
            f.write(f"{'='*60}\n\n")
            
            f.write("📋 目录导航\n")
            f.write(f"{'-'*30}\n")
            for idx, file in enumerate(processed_files, 1):
                safe_name = safe_text(file.path.name)
                f.write(f"{idx}. {safe_name}\n")
            f.write("\n")
            
            for idx, file in enumerate(processed_files, 1):
                status_icon = "✅" if file.status.value == "已完成" else "❌" if file.status.value == "失败" else "⏭️"
                safe_name = safe_text(file.path.name)
                
                f.write(f"{'='*60}\n")
                f.write(f"{status_icon} {idx}. {safe_name}\n")
                f.write(f"{'-'*60}\n")
                f.write(f"类型: {safe_text(file.file_type.value.upper())}\n")
                f.write(f"路径: {safe_text(str(file.path))}\n")
                f.write(f"Token: {file.token_usage or 0}\n")
                f.write("\n")
                
                if file.summary:
                    f.write(f"{safe_text(file.summary)}\n")
                elif file.error_message:
                    f.write(f"错误: {safe_text(file.error_message)}\n")
                
                f.write("\n")
        
        return output_path


class PDFOutputGenerator:
    """PDF格式生成器（封装）"""
    
    def __init__(self):
        self.generator = PDFGenerator() if PDF_AVAILABLE else None
    
    def is_available(self):
        return PDF_AVAILABLE and self.generator is not None
    
    def generate_document(self, processed_files, task_result, output_path, title="文档汇总总结"):
        if not self.is_available():
            raise ImportError("需要安装 reportlab 库: pip install reportlab")
        return self.generator.generate_document(processed_files, task_result, output_path, title)


class DOCXOutputGenerator:
    """DOCX格式生成器（封装）"""
    
    def __init__(self):
        self.generator = DOCXGenerator() if DOCX_AVAILABLE else None
    
    def is_available(self):
        return DOCX_AVAILABLE and self.generator is not None
    
    def generate_document(self, processed_files, task_result, output_path, title="文档汇总总结"):
        if not self.is_available():
            raise ImportError("需要安装 python-docx 库: pip install python-docx")
        return self.generator.generate_document(processed_files, task_result, output_path, title)


class JSONOutputGenerator:
    """JSON格式生成器（封装）"""
    
    def __init__(self):
        self.generator = JSONGenerator() if JSON_AVAILABLE else None
    
    def is_available(self):
        return JSON_AVAILABLE and self.generator is not None
    
    def generate_document(self, processed_files, task_result, output_path, title="文档汇总总结"):
        if not self.is_available():
            raise ImportError("JSON生成器不可用")
        return self.generator.generate_document(processed_files, task_result, output_path, title)


# 格式映射
OUTPUT_FORMAT_MAP = {
    "html": {
        "name": "HTML+MathJax公式渲染",
        "extension": ".html",
        "generator": HTMLMathJaxGenerator,
        "available": True
    },
    "txt": {
        "name": "纯文本格式",
        "extension": ".txt",
        "generator": TXTGenerator,
        "available": True
    },
    "markdown": {
        "name": "Markdown格式",
        "extension": ".md",
        "generator": MarkdownGenerator,
        "available": True
    },
    "pdf": {
        "name": "PDF文档",
        "extension": ".pdf",
        "generator": PDFOutputGenerator,
        "available": PDF_AVAILABLE
    },
    "docx": {
        "name": "Word文档",
        "extension": ".docx",
        "generator": DOCXOutputGenerator,
        "available": DOCX_AVAILABLE
    },
    "json": {
        "name": "JSON数据",
        "extension": ".json",
        "generator": JSONOutputGenerator,
        "available": JSON_AVAILABLE
    }
}


def get_output_formats():
    """获取所有可用的输出格式"""
    return {k: v for k, v in OUTPUT_FORMAT_MAP.items() if v["available"]}


def get_generator(format_type):
    """获取指定格式的生成器"""
    format_info = OUTPUT_FORMAT_MAP.get(format_type)
    if not format_info:
        raise ValueError(f"不支持的输出格式: {format_type}")
    if not format_info["available"]:
        raise ValueError(f"格式 {format_type} 不可用，请安装相关依赖")
    return format_info["generator"]()


def get_file_extension(format_type):
    """获取格式对应的文件扩展名"""
    format_info = OUTPUT_FORMAT_MAP.get(format_type)
    if not format_info:
        raise ValueError(f"不支持的输出格式: {format_type}")
    return format_info["extension"]

