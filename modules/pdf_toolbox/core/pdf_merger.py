import PyPDF2
import os

def merge_pdfs(pdf_files, output_path):
    if not pdf_files:
        return {
            'success': False,
            'message': '未选择任何PDF文件'
        }
    
    missing_files = [f for f in pdf_files if not os.path.exists(f)]
    if missing_files:
        return {
            'success': False,
            'message': f'以下文件不存在: {", ".join(missing_files)}'
        }
    
    output_dir = os.path.dirname(output_path)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    try:
        pdf_writer = PyPDF2.PdfWriter()
        merged_count = 0
        
        for pdf_file in pdf_files:
            with open(pdf_file, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    pdf_writer.add_page(page)
                merged_count += 1
        
        with open(output_path, 'wb') as output_file:
            pdf_writer.write(output_file)
        
        return {
            'success': True,
            'message': f'合并成功',
            'merged_count': merged_count
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'合并失败: {str(e)}'
        }

def merge_pdfs_from_folder(input_folder, output_path):
    if not os.path.exists(input_folder):
        return {'success': False, 'message': f'输入文件夹不存在: {input_folder}'}
    
    pdf_files = sorted([
        os.path.join(input_folder, f) 
        for f in os.listdir(input_folder) 
        if f.lower().endswith('.pdf')
    ])
    
    if not pdf_files:
        return {'success': False, 'message': '输入文件夹中没有PDF文件'}
    
    return merge_pdfs(pdf_files, output_path)