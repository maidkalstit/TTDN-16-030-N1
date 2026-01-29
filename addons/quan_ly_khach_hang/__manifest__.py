# -*- coding: utf-8 -*-
# file: quan_ly_khach_hang/__manifest__.py
{
    'name': 'Quản lý Khách hàng',
    'version': '1.0',
    'summary': 'Hệ thống quản lý quan hệ khách hàng chuyên nghiệp',
    'description': """
        Module Quản lý Khách hàng - CRM Lite
        ====================================
        
        Chức năng chính:
        - Quản lý thông tin khách hàng & đối tác
        - **AI-powered Business Card Extraction** (Gemini API)
        - Phân hạng khách hàng (Bronze, Silver, Gold, Platinum)
        - Theo dõi nguồn khách hàng (Facebook, Website, Giới thiệu...)
        - Đánh giá tiềm năng khách hàng (1-100)
        - Quản lý lĩnh vực kinh doanh (B2B)
        - Giao diện Kanban hiện đại
        - Tích hợp Chatter cho ghi chú & hoạt động
        
        Module này kế thừa và mở rộng res.partner để đảm bảo tương thích
        với hệ sinh thái Odoo, đồng thời cung cấp giao diện riêng biệt
        cho quản lý khách hàng.
    """,
    'author': 'Sinh viên FitDNU',
    'website': 'http://www.fitdnu.edu.vn',
    'category': 'Sales/CRM',
    'version': '1.0',
    
    # Dependencies - quan_ly_hop_dong must load first for One2many to work
    'depends': ['base', 'mail', 'contacts', 'nhan_su'],
    
    # Data files - loaded in order
    'data': [
        'security/ir.model.access.csv',
        'views/nguon_khach_hang_view.xml',
        'views/khach_hang_view.xml',
        'views/menu.xml',
    ],
    
    # Module configuration
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
