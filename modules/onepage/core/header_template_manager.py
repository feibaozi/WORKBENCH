import json
import os
from datetime import datetime


class HeaderTemplate:
    """列名模板类"""
    def __init__(self, id, name, headers, created_at=None, used_count=0):
        self.id = id
        self.name = name
        self.headers = headers
        self.created_at = created_at if created_at else datetime.now().isoformat()
        self.used_count = used_count
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'headers': self.headers,
            'created_at': self.created_at,
            'used_count': self.used_count
        }


class HeaderTemplateManager:
    """列名模板管理器"""
    def __init__(self, config_file=None):
        if config_file is None:
            self.config_file = os.path.join(
                os.path.dirname(__file__), 
                '..', 
                'config', 
                'header_templates.json'
            )
        else:
            self.config_file = config_file
        
        self.templates = []
        self.load_templates()
    
    def load_templates(self):
        """加载模板配置"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.templates = [
                        HeaderTemplate(**template_data) 
                        for template_data in data.get('templates', [])
                    ]
            except Exception:
                self.templates = []
        else:
            self.templates = []
    
    def save_templates(self):
        """保存模板配置"""
        os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
        data = {
            'templates': [template.to_dict() for template in self.templates]
        }
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    
    def add_template(self, name, headers):
        """添加新模板"""
        template_id = f"template_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        template = HeaderTemplate(template_id, name, headers.copy())
        self.templates.append(template)
        self.save_templates()
        return template
    
    def get_template(self, template_id):
        """根据ID获取模板"""
        for template in self.templates:
            if template.id == template_id:
                return template
        return None
    
    def get_template_by_name(self, name):
        """根据名称获取模板"""
        for template in self.templates:
            if template.name == name:
                return template
        return None
    
    def update_template(self, template_id, name=None, headers=None):
        """更新模板"""
        template = self.get_template(template_id)
        if template:
            if name is not None:
                template.name = name
            if headers is not None:
                template.headers = headers.copy()
            self.save_templates()
            return True
        return False
    
    def delete_template(self, template_id):
        """删除模板"""
        template = self.get_template(template_id)
        if template:
            self.templates.remove(template)
            self.save_templates()
            return True
        return False
    
    def list_templates(self):
        """获取所有模板列表"""
        return self.templates.copy()
    
    def search_templates(self, keyword=None):
        """搜索模板"""
        if not keyword:
            return self.templates.copy()
        
        keyword = keyword.lower()
        return [
            template for template in self.templates
            if keyword in template.name.lower()
        ]
    
    def use_template(self, template_id):
        """使用模板（增加使用次数）"""
        template = self.get_template(template_id)
        if template:
            template.used_count += 1
            self.save_templates()
            return template.headers.copy()
        return None
    
    def get_all_names(self):
        """获取所有模板名称"""
        return [template.name for template in self.templates]
    
    def is_name_exists(self, name):
        """检查名称是否已存在"""
        return any(template.name == name for template in self.templates)