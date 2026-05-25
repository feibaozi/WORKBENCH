
import re
from typing import List, Tuple, Optional

class FormulaDetector:
    """公式检测与提取器"""
    
    def __init__(self):
        self.formula_patterns = [
            r'\$([^\$]+)\$',  # 行内公式 $...$
            r'\$\$([^\$]+)\$\$',  # 块级公式 $$...$$
            r'\\\[([^\]]+)\]\\',  # LaTeX块公式 \[...\]
            r'\\\(([^\)]+)\)\\',  # LaTeX行内公式 \(...\)
        ]
    
    def detect_formulas(self, text: str) -> List[Tuple[int, int, str]]:
        """检测文本中的公式，返回位置和内容"""
        formulas = []
        for pattern in self.formula_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                formulas.append((match.start(), match.end(), match.group(1)))
        return formulas
    
    def extract_formulas(self, text: str) -> List[str]:
        """提取所有公式内容"""
        formulas = []
        for pattern in self.formula_patterns:
            matches = re.findall(pattern, text)
            formulas.extend(matches)
        return formulas


class FormulaOptimizer:
    """公式优化与格式化"""
    
    def __init__(self):
        self.operator_map = {
            '<=': r'\leq',
            '>=': r'\geq',
            '!=': r'\neq',
            '<': r'\lt',
            '>': r'\gt',
            '~=': r'\approx',
            '+-': r'\pm',
        }
    
    def optimize_formula(self, latex: str) -> str:
        """优化LaTeX公式"""
        result = latex.strip()
        
        for old, new in self.operator_map.items():
            result = result.replace(old, new)
        
        return result
    
    def ensure_latex_format(self, formula: str) -> str:
        """确保公式是标准LaTeX格式"""
        if formula.startswith('$') and formula.endswith('$'):
            formula = formula[1:-1]
        if formula.startswith(r'\[') and formula.endswith(r'\]'):
            formula = formula[2:-2]
        if formula.startswith(r'\(') and formula.endswith(r'\)'):
            formula = formula[2:-2]
        
        return formula.strip()

class FormulaUtils:
    """公式工具函数集"""
    
    @staticmethod
    def is_formula(text: str) -> bool:
        """判断文本是否包含公式"""
        patterns = [r'\$', r'\\\[', r'\\\(']
        return any(re.search(p, text) for p in patterns)
    
    @staticmethod
    def normalize_formula_delimiters(text: str) -> str:
        """标准化公式分隔符"""
        # 统一为 $...$ 和 $$...$$
        text = re.sub(r'\\\[([^\]]+)\]\\', r'$$\1$$', text)
        text = re.sub(r'\\\(([^\)]+)\)\\', r'$\1$', text)
        return text

