from abc import ABC, abstractmethod


class ProcessingStrategy(ABC):

    @abstractmethod
    def get_mode_name(self) -> str: ...

    @abstractmethod
    def get_business_category_filter(self) -> dict: ...

    @abstractmethod
    def should_exclude_cash_management(self) -> bool: ...

    @abstractmethod
    def get_custom_filters(self) -> list: ...

    @abstractmethod
    def get_keyword_sheets(self) -> list: ...

    @abstractmethod
    def get_output_folders(self) -> list: ...

    @abstractmethod
    def write_output(self, writer, df_base, df_filtered, mapping, keywords, output_dir): ...
