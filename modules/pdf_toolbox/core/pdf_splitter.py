import PyPDF2
import os

def parse_page_spec(page_spec):
    pages = []
    
    if not page_spec or not page_spec.strip():
        return None
    
    parts = page_spec.split(',')
    
    for part in parts:
        part = part.strip()
        if '-' in part:
            try:
                start, end = part.split('-')
                start = int(start.strip())
                end = int(end.strip())
                for p in range(start, end + 1):
                    if p not in pages:
                        pages.append(p)
            except ValueError:
                return None
        else:
            try:
                page = int(part.strip())
                if page not in pages:
                    pages.append(page)
            except ValueError:
                return None
    
    pages.sort()
    return pages

def split_pdf(input_pdf, output_pdf, page_spec):
    if not os.path.exists(input_pdf):
        return {
            'success': False,
            'message': f'输入文件不存在: {input_pdf}'
        }
    
    pages = parse_page_spec(page_spec)
    if pages is None or len(pages) == 0:
        return {
            'success': False,
            'message': '无效的页码范围格式'
        }
    
    output_dir = os.path.dirname(output_pdf)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    try:
        with open(input_pdf, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            total_pages = len(pdf_reader.pages)
            
            pdf_writer = PyPDF2.PdfWriter()
            extracted_count = 0
            
            for page_num in pages:
                if 1 <= page_num <= total_pages:
                    page = pdf_reader.pages[page_num - 1]
                    pdf_writer.add_page(page)
                    extracted_count += 1
            
            if extracted_count == 0:
                return {
                    'success': False,
                    'message': '没有有效的页码可提取'
                }
            
            with open(output_pdf, 'wb') as output_file:
                pdf_writer.write(output_file)
            
            return {
                'success': True,
                'message': f'拆分成功',
                'extracted_pages': extracted_count,
                'total_pages': total_pages
            }
    except Exception as e:
        return {
            'success': False,
            'message': f'拆分失败: {str(e)}'
        }

def batch_split_pdf(input_folder, output_folder, page_spec):
    results = []
    
    if not os.path.exists(input_folder):
        return {'success': False, 'message': f'输入文件夹不存在: {input_folder}', 'results': []}
    
    if not os.path.exists(output_folder):
        os.makedirs(output_folder, exist_ok=True)
    
    pdf_files = [f for f in os.listdir(input_folder) if f.lower().endswith('.pdf')]
    
    if not pdf_files:
        return {'success': False, 'message': '输入文件夹中没有PDF文件', 'results': []}
    
    for filename in pdf_files:
        input_path = os.path.join(input_folder, filename)
        base_name = os.path.splitext(filename)[0]
        output_filename = f"{base_name}_pages_{page_spec.replace(',', '_').replace('-', 'to')}.pdf"
        output_path = os.path.join(output_folder, output_filename)
        
        result = split_pdf(input_path, output_path, page_spec)
        result['filename'] = filename
        results.append(result)
    
    success_count = sum(1 for r in results if r['success'])
    total_count = len(results)
    
    return {
        'success': success_count > 0,
        'message': f'批量拆分完成，成功 {success_count}/{total_count}',
        'results': results
    }