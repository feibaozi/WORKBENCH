import os
import json
import shutil
from datetime import datetime
from PyQt5.QtCore import QObject, pyqtSignal
from pathlib import Path


class Template:
    """单个模板的数据结构"""
    def __init__(self, template_id, name, category="默认", file_path="", 
                 original_filename="", created_at=None, tags=None):
        self.id = template_id
        self.name = name
        self.category = category
        self.file_path = file_path
        self.original_filename = original_filename
        self.created_at = created_at or datetime.now()
        self.tags = tags or []
        self.updated_at = self.created_at
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "file_path": self.file_path,
            "original_filename": self.original_filename,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "tags": self.tags
        }
    
    @classmethod
    def from_dict(cls, data):
        template = cls(
            template_id=data["id"],
            name=data["name"],
            category=data["category"],
            file_path=data["file_path"],
            original_filename=data["original_filename"],
            created_at=datetime.fromisoformat(data["created_at"])
        )
        template.updated_at = datetime.fromisoformat(data["updated_at"])
        template.tags = data.get("tags", [])
        return template


class TemplateLibrary(QObject):
    """模板库管理类"""
    template_added = pyqtSignal(str)  # 模板添加信号
    template_updated = pyqtSignal(str)
    template_deleted = pyqtSignal(str)
    library_updated = pyqtSignal()
    
    def __init__(self, base_dir=None):
        super().__init__()
        if base_dir is None:
            self.base_dir = Path(__file__).parent.parent / "templates"
        else:
            self.base_dir = Path(base_dir)
        
        self.storage_dir = self.base_dir / "storage"
        self.metadata_file = self.base_dir / "templates.json"
        self.templates = []
        self._ensure_directories()
        self._load_metadata()
    
    def _ensure_directories(self):
        """确保必要的目录存在"""
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
    
    def _load_metadata(self):
        """加载模板元数据"""
        if self.metadata_file.exists():
            try:
                with open(self.metadata_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.templates = [Template.from_dict(t) for t in data]
            except Exception as e:
                print(f"加载模板元数据失败: {e}")
                self.templates = []
    
    def _save_metadata(self):
        """保存模板元数据"""
        try:
            with open(self.metadata_file, 'w', encoding='utf-8') as f:
                json.dump([t.to_dict() for t in self.templates], f, ensure_ascii=False, indent=4)
            self.library_updated.emit()
        except Exception as e:
            raise Exception(f"保存模板元数据失败: {e}")
    
    def _generate_id(self):
        """生成新的模板ID"""
        return f"template_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
    
    def get_templates(self):
        """获取所有模板"""
        return self.templates
    
    def get_template_by_id(self, template_id):
        """根据ID获取模板"""
        for template in self.templates:
            if template.id == template_id:
                return template
        return None
    
    def get_categories(self):
        """获取所有分类"""
        categories = set()
        for template in self.templates:
            categories.add(template.category)
        return sorted(categories)
    
    def add_template(self, source_file_path, name=None, category="默认", tags=None):
        """
        添加上传的模板"""
        source_path = Path(source_file_path)
        if not source_path.exists():
            raise FileNotFoundError(f"文件不存在: {source_file_path}")
        
        template_id = self._generate_id()
        extension = source_path.suffix.lower()
        
        if extension not in ['.docx', '.doc']:
            raise ValueError(f"不支持的文件格式: {extension}")
        
        storage_filename = f"{template_id}{extension}"
        storage_path = self.storage_dir / storage_filename
        
        try:
            shutil.copy2(source_path, storage_path)
        except Exception as e:
            raise Exception(f"复制文件失败: {e}")
        
        if name is None:
            name = source_path.stem
        
        template = Template(
            template_id=template_id,
            name=name,
            category=category,
            file_path=str(storage_path),
            original_filename=source_path.name,
            tags=tags or []
        )
        
        self.templates.append(template)
        self._save_metadata()
        self.template_added.emit(template_id)
        return template
    
    def update_template(self, template_id, name=None, category=None, tags=None):
        """更新模板信息"""
        template = self.get_template_by_id(template_id)
        if not template:
            raise ValueError("模板不存在")
        
        if name:
            template.name = name
        if category:
            template.category = category
        if tags is not None:
            template.tags = tags
        
        template.updated_at = datetime.now()
        self._save_metadata()
        self.template_updated.emit(template_id)
        return template
    
    def update_template_file(self, template_id, new_source_path):
        """更新模板文件"""
        template = self.get_template_by_id(template_id)
        if not template:
            raise ValueError("模板不存在")
        
        source_path = Path(new_source_path)
        if not source_path.exists():
            raise FileNotFoundError(f"文件不存在: {new_source_path}")
        
        extension = source_path.suffix.lower()
        if extension not in ['.docx', '.doc']:
            raise ValueError(f"不支持的文件格式: {extension}")
        
        old_storage_path = Path(template.file_path)
        if old_storage_path.exists():
            old_storage_path.unlink()
        
        new_storage_filename = f"{template_id}{extension}"
        new_storage_path = self.storage_dir / new_storage_filename
        
        shutil.copy2(source_path, new_storage_path)
        
        template.file_path = str(new_storage_path)
        template.original_filename = source_path.name
        template.updated_at = datetime.now()
        
        self._save_metadata()
        self.template_updated.emit(template_id)
        return template
    
    def delete_template(self, template_id):
        """删除模板"""
        template = self.get_template_by_id(template_id)
        if not template:
            raise ValueError("模板不存在")
        
        storage_path = Path(template.file_path)
        if storage_path.exists():
            try:
                storage_path.unlink()
            except Exception as e:
                print(f"删除模板文件失败: {e}")
        
        self.templates = [t for t in self.templates if t.id != template_id]
        self._save_metadata()
        self.template_deleted.emit(template_id)
    
    def search_templates(self, keyword):
        """搜索模板"""
        keyword = keyword.lower()
        results = []
        for template in self.templates:
            if (keyword in template.name.lower() or
                keyword in template.category.lower() or
                any(keyword in tag.lower() for tag in template.tags)):
                results.append(template)
        return results
    
    def get_templates_by_category(self, category):
        """按分类获取模板"""
        category = category.lower()
        results = []
        for template in self.templates:
            if category == 'all' or template.category.lower() == category:
                results.append(template)
        return results
    
    def get_templates_by_tags(self, tags):
        """按标签获取模板"""
        results = []
        for template in self.templates:
            if any(tag in template.tags for tag in tags):
                results.append(template)
        return results
