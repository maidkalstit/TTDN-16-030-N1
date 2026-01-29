# file: quan_ly_hop_dong/__manifest__.py
{
    'name': 'Quản lý Văn bản & Số hóa AI',
    'version': '2.0',
    'summary': 'Hệ thống tích hợp Văn bản - Nhân sự - Khách hàng với AI Gemini',
    'description': """
        Hệ thống quản lý văn bản tích hợp với AI:
        - Quản lý văn bản/hợp đồng với AI tự động trích xuất
        - Liên kết chặt chẽ Nhân sự ↔ Khách hàng ↔ Văn bản
        - Tính toán KPI tự động cho nhân viên
        - Phân hạng khách hàng thông minh
        - Dashboard tổng quan
    """,
    'author': 'Sinh viên FitDNU',
    'category': 'Business',
    'depends': [
        'base',
        'mail',
        'nhan_su',
        'quan_ly_khach_hang',
        ],
    'data': [
        'security/ir.model.access.csv',
        'views/ai_scan_wizard_view.xml',
        'views/van_ban_view.xml',
        'views/dashboard_view.xml',
        'views/analytics.xml',
        'views/khach_hang_extend_view.xml',
       
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}