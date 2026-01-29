# file: quan_ly_van_ban.py
import base64
import json
import logging
import re
from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import UserError

# Đảm bảo đã cài: pip install google-genai
from google import genai
from google.genai import types

_logger = logging.getLogger(__name__)

class QuanLyVanBan(models.Model):
    _name = 'quan.ly.van.ban'
    _description = 'Quản lý Văn bản & Hợp đồng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'
    _order = 'ngay_ky desc, id desc'

    # === 1. KHAI BÁO DỮ LIỆU ===
    name = fields.Char(string='Số Văn bản', required=True, copy=False, readonly=True, default=lambda self: _('Mới'))
    
    # Liên kết module
    partner_id = fields.Many2one('res.partner', string='Khách hàng', tracking=True, index=True)
    employee_id = fields.Many2one('nhan_vien', string='Nhân viên phụ trách', tracking=True, index=True)
    
    # [FIX LỖI RPC_ERROR]: Thêm filename='ten_file' để Odoo xử lý file binary chuẩn
    document_file = fields.Binary(string='File Văn bản', attachment=True, filename='ten_file')
    ten_file = fields.Char(string='Tên file')
    
    document_type = fields.Selection([
        ('hop_dong', 'Hợp đồng'), ('bao_gia', 'Báo giá'),
        ('phap_ly', 'Pháp lý'), ('khac', 'Khác')
    ], string='Loại văn bản', default='hop_dong', tracking=True)
    
    ngay_ky = fields.Date(string='Ngày ký/Ban hành', default=fields.Date.today, tracking=True)
    
    currency_id = fields.Many2one('res.currency', string='Tiền tệ', 
        default=lambda self: self.env.company.currency_id, required=True)
    value = fields.Monetary(string='Giá trị hợp đồng', currency_field='currency_id', tracking=True)
    noi_dung_tom_tat = fields.Text(string='Nội dung chính')
    
    status = fields.Selection([
        ('nhap', 'Dự thảo'), ('hieu_luc', 'Hiệu lực'), ('da_thanh_ly', 'Đã thanh lý')
    ], string='Trạng thái', default='nhap', tracking=True)
    
    _sql_constraints = [
        ('name_unique', 'unique(name)', 'Số văn bản phải là duy nhất!'),
        ('value_positive', 'CHECK(value >= 0)', 'Giá trị phải >= 0!'),
    ]

    # === 2. HÀM HỖ TRỢ XỬ LÝ ===
    def _detect_mime_type(self, filename):
        """Xác định loại file để gửi cho AI"""
        if not filename: return None
        import os
        ext = os.path.splitext(filename.lower())[1]
        # Map đuôi file sang MIME type chuẩn
        return {
            '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
            '.png': 'image/png', '.webp': 'image/webp', 
            '.pdf': 'application/pdf'
        }.get(ext)

    def _parse_date(self, date_str):
        """Chuyển đổi ngày tháng từ AI sang chuẩn Odoo (YYYY-MM-DD)"""
        if not date_str: return fields.Date.today()
        try:
            # Ưu tiên format Việt Nam: 02/02/2026
            return datetime.strptime(date_str, '%d/%m/%Y').strftime('%Y-%m-%d')
        except ValueError:
            try:
                # Thử format Quốc tế: 2026-02-02
                return datetime.strptime(date_str, '%Y-%m-%d').strftime('%Y-%m-%d')
            except ValueError:
                return fields.Date.today()

    # === 3. CHỨC NĂNG CHÍNH: AI SCAN ===
    def action_scan_ai(self):
        """Gửi file sang Google Gemini để trích xuất dữ liệu"""
        self.ensure_one()
        if not self.name or self.name == 'Mới':
            self.name = 'Đang xử lý AI...'
        
        # 3.1 Kiểm tra cấu hình & File
        api_key = self.env['ir.config_parameter'].sudo().get_param('gemini.api_key')
        if not api_key: raise UserError("Chưa cấu hình 'gemini.api_key'!")
        if not self.document_file: raise UserError("Vui lòng upload file văn bản!")

        mime_type = self._detect_mime_type(self.ten_file)
        if not mime_type: raise UserError("Chỉ hỗ trợ file ảnh (JPG, PNG) hoặc PDF.")

        try:
            # 3.2 Kết nối Gemini Client
            client = genai.Client(api_key=api_key)
            image_data = base64.b64decode(self.document_file)
            
            # 3.3 Định nghĩa cấu trúc dữ liệu mong muốn (JSON Schema)
            response_schema = types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "so_van_ban": types.Schema(type=types.Type.STRING),
                    "ngay_ky": types.Schema(type=types.Type.STRING, description="Ngày ký (DD/MM/YYYY)"),
                    "tong_tien": types.Schema(type=types.Type.NUMBER),
                    "tom_tat": types.Schema(type=types.Type.STRING),
                    "ten_doi_tac": types.Schema(type=types.Type.STRING),
                    "ten_nhan_vien": types.Schema(type=types.Type.STRING)
                },
                required=["so_van_ban", "ngay_ky", "tong_tien"]
            )
            
            # 3.4 Câu lệnh (Prompt) tối ưu cho việc tìm tên
            prompt = """
            Bạn là trợ lý hành chính chuyên nghiệp. Hãy trích xuất thông tin từ tài liệu này.
            QUY TẮC QUAN TRỌNG:
            1. ten_doi_tac: Trích xuất TÊN ĐẦY ĐỦ của công ty đối tác/khách hàng. 
               - Lấy cả phần tên viết tắt trong ngoặc nếu có (VD: Công ty A (VNG)).
               - Bỏ qua tên người đại diện.
            2. ten_nhan_vien: Trích xuất TÊN NGƯỜI phụ trách.
               - Bỏ các danh xưng Ông/Bà/Mr/Ms.
            """
 
            # 3.5 Gửi yêu cầu (Dùng model flash mới nhất)
            response = client.models.generate_content(
                model='gemini-flash-latest',
                contents=[prompt, types.Part.from_bytes(data=image_data, mime_type=mime_type)],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema
                )
            )
            
            data = json.loads(response.text)
            _logger.info(f"AI OUTPUT: {data}")

            # 3.6 Chuẩn bị dữ liệu cập nhật
            vals = {
                'name': data.get('so_van_ban', 'Mới'),
                'ngay_ky': self._parse_date(data.get('ngay_ky')),
                'value': float(data.get('tong_tien', 0)),
                'noi_dung_tom_tat': data.get('tom_tat', ''),
            }

            # 3.7 SMART MATCHING: Tìm kiếm thông minh
            
            # --- Tìm Khách Hàng (Theo Từ khóa) ---
            if data.get('ten_doi_tac'):
                partner = self._find_partner_smart(data['ten_doi_tac'])
                if partner:
                    vals['partner_id'] = partner.id
                    _logger.info(f"✅ Đã map đối tác: {partner.name}")
                else:
                    # Nếu không thấy, ghi log để kiểm tra
                    _logger.warning(f"❌ Không tìm thấy đối tác: {data['ten_doi_tac']}")

            # --- Tìm Nhân Viên (Theo Tên) ---
            if data.get('ten_nhan_vien'):
                employee = self._find_employee_smart(data['ten_nhan_vien'])
                if employee:
                    vals['employee_id'] = employee.id
                    _logger.info(f"✅ Đã map nhân viên: {employee.name}")
                    
                    # Gửi thông báo (Chatter)
                    employee.message_post(body=f"Bạn được chỉ định hồ sơ: {vals['name']}", subject="AI Assignment")

            # 3.8 Lưu kết quả vào Database
            self.write(vals)
            
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'quan.ly.van.ban',
                'res_id': self.id,
                'view_mode': 'form',
                'target': 'current'
            }

        except Exception as e:
            # Bắt lỗi để hiển thị popup cho người dùng dễ hiểu
            raise UserError(f"Lỗi xử lý AI: {str(e)}")

    # === 4. THUẬT TOÁN TÌM KIẾM (SMART SEARCH) ===

    def _find_partner_smart(self, name):
        """Tìm khách hàng thông minh (Bỏ từ rác, tìm theo từ khóa chính)"""
        if not name: return False
        Partner = self.env['res.partner']
        
        # Bước 1: Tìm chính xác (Ưu tiên tuyệt đối)
        p = Partner.search([('name', 'ilike', name.strip())], limit=1)
        if p: return p

        # Bước 2: Tìm theo TỪ KHÓA (Logic nâng cao)
        # Ví dụ AI đưa: "Công ty Cổ phần VNG (VNGGames)"
        # Ta sẽ tách ra, loại bỏ: "Công", "ty", "Cổ", "phần"
        # Chỉ tìm theo: "VNG", "VNGGames" -> Khả năng trúng 99%
        
        ignored_words = [
            'công', 'ty', 'cp', 'cổ', 'phần', 'tnhh', 'tập', 'đoàn', 
            'chi', 'nhánh', 'bên', 'a', 'b', 'đối', 'tác', 'thương', 'mại'
        ]
        
        # Làm sạch chuỗi
        clean_name = name.lower()
        # Thay thế các ký tự đặc biệt bằng khoảng trắng
        for char in ['(', ')', '-', '.', ',', '"', "'"]:
            clean_name = clean_name.replace(char, ' ')
            
        words = clean_name.split()
        
        # Lọc ra các từ khóa đắt giá (không nằm trong danh sách loại bỏ và dài > 2 ký tự)
        keywords = [w for w in words if w not in ignored_words and len(w) > 2]
        
        for kw in keywords:
            # Tìm xem có khách hàng nào tên chứa từ khóa này không
            p = Partner.search([('name', 'ilike', kw)], limit=1)
            if p: return p
            
        return False

    def _find_employee_smart(self, name):
        """Tìm nhân viên thông minh"""
        if not name: return None
        Employee = self.env['nhan_vien']
        clean_name = name.strip()
        
        # Tìm chính xác/gần đúng
        e = Employee.search([('name', 'ilike', clean_name)], limit=1)
        if e: return e
        
        # Tìm ngược: Tên trong DB là tập con của tên AI (phòng trường hợp AI thêm chức danh)
        # VD: AI="Ông Nguyễn Văn A", DB="Nguyễn Văn A"
        all_emps = Employee.search_read([], ['id', 'name'])
        for emp in all_emps:
            if emp['name'] and len(emp['name']) > 2:
                if emp['name'].lower() in clean_name.lower():
                    return Employee.browse(emp['id'])
        return None