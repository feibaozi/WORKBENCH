import subprocess
import os

def compress_pdf(input_pdf, output_pdf, quality='ebook'):
    current_dir = os.path.dirname(os.path.abspath(__file__))
    gs_path = os.path.join(current_dir, '..', 'gs10.07.0', 'bin', 'gswin64.exe')
    gs_path = os.path.abspath(gs_path)
    
    if not os.path.exists(gs_path):
        return {
            'success': False,
            'message': '未找到Ghostscript，请确保已安装Ghostscript'
        }
    
    if not os.path.exists(input_pdf):
        return {
            'success': False,
            'message': f'输入文件不存在: {input_pdf}'
        }
    
    output_dir = os.path.dirname(output_pdf)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    command = [
        gs_path,
        '-sDEVICE=pdfwrite',
        '-dCompatibilityLevel=1.4',
        f'-dPDFSETTINGS=/{quality}',
        '-dNOPAUSE',
        '-dQUIET',
        '-dBATCH',
        f'-sOutputFile={output_pdf}',
        input_pdf
    ]
    
    try:
        subprocess.run(command, check=True, capture_output=True)
        
        if not os.path.exists(output_pdf):
            return {
                'success': False,
                'message': '压缩命令执行成功，但输出文件未生成'
            }
        
        original_size = os.path.getsize(input_pdf) / (1024 * 1024)
        compressed_size = os.path.getsize(output_pdf) / (1024 * 1024)
        reduction = ((original_size - compressed_size) / original_size) * 100
        
        return {
            'success': True,
            'message': '压缩成功',
            'original_size': round(original_size, 2),
            'compressed_size': round(compressed_size, 2),
            'reduction': round(reduction, 2)
        }
    except subprocess.CalledProcessError as e:
        return {
            'success': False,
            'message': f'压缩失败: {str(e)}'
        }
    except Exception as e:
        return {
            'success': False,
            'message': f'压缩失败: {str(e)}'
        }

def batch_compress_pdf(input_folder, output_folder, quality='ebook'):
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
        output_path = os.path.join(output_folder, f"compressed_{filename}")
        
        result = compress_pdf(input_path, output_path, quality)
        result['filename'] = filename
        results.append(result)
    
    success_count = sum(1 for r in results if r['success'])
    total_count = len(results)
    
    return {
        'success': success_count > 0,
        'message': f'批量压缩完成，成功 {success_count}/{total_count}',
        'results': results
    }