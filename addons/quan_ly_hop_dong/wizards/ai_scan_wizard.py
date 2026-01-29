# file: quan_ly_hop_dong/wizards/ai_scan_wizard.py
import base64
import json
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError

import google.generativeai as genai

_logger = logging.getLogger(__name__)

class AIScanWizard(models.TransientModel):
    _name = 'ai.scan.wizard'
    _description = 'Wizard AI quét và tạo văn bản tự động'
    
    # === UPLOAD FILE ===
    document_file = fields.Binary(
        string='Upload File Văn bản',
        required=True,
        help='Tải lên ảnh chụp hoặc PDF scan của văn bản'
    )
    filename = fields.Char(string='Tên file')
    
    # === KẾT QUẢ AI ===
    ai_result_json = fields.Text(
        string='Kết quả AI (JSON)',
        readonly=True,
        help='Kết quả trích xuất từ AI sẽ hiển thị ở đây'
    )
    
    # === GỢI Ý TỰ ĐỘNG ===
    suggested_partner_id = fields.Many2one(
        'res.partner',
        string='Khách hàng (AI gợi ý)',
        readonly=True,
        help='AI tự động tìm khách hàng dựa trên tên trong văn bản'
    )
    
    suggested_employee_id = fields.Many2one(
        'nhan_vien',
        string='Nhân viên (AI gợi ý)',
        readonly=True,
        help='AI tự động tìm nhân viên dựa trên tên trong văn bản'
    )
    
    # === DỮ LIỆU TRÍCH XUẤT ===
    extracted_name = fields.Char(string='Số văn bản', readonly=True)
    extracted_date = fields.Date(string='Ngày ký', readonly=True)
    extracted_value = fields.Float(string='Giá trị', readonly=True)
    extracted_content = fields.Text(string='Nội dung', readonly=True)
    
    # === NGƯỜI DÙNG CHỌN (NẾU AI KHÔNG TÌM THẤY) ===
    manual_partner_id = fields.Many2one(
        'res.partner',
        string='Chọn khách hàng thủ công',
        help='Nếu AI không tìm thấy, hãy chọn thủ công'
    )
    
    manual_employee_id = fields.Many2one(
        'nhan_vien',
        string='Chọn nhân viên thủ công',
        help='Nếu AI không tìm thấy, hãy chọn thủ công'
    )
    
    document_type = fields.Selection([
        ('hop_dong', 'Hợp đồng'),
        ('bao_gia', 'Báo giá'),
        ('phap_ly', 'Pháp lý'),
        ('khac', 'Khác')
    ], string='Loại văn bản', default='hop_dong')
    
    # === BUTTON ACTIONS ===
    def action_extract_ai(self):
        """
        Bước 1: Gọi AI để trích xuất thông tin
        """
        self.ensure_one()
        
        if not self.document_file:
            raise UserError("Vui lòng upload file trước!")
        
        # Lấy API Key
        api_key = self.env['ir.config_parameter'].sudo().get_param('gemini.api_key')
        if not api_key:
            raise UserError(
                "⚠️ Chưa cấu hình Google Gemini API Key!\n\n"
                "Để sử dụng tính năng này, vui lòng:\n"
                "1. Vào Cài đặt (Settings) > Kỹ thuật (Technical) > Tham số hệ thống (System Parameters).\n"
                "2. Tạo mới Key: 'gemini.api_key'\n"
                "3. Điền API Key của bạn vào ô Value."
            )
        try:
            # Chuẩn bị ảnh
            image_data = base64.b64decode(self.document_file)
            
            # Prompt
            model = genai.GenerativeModel('gemini-1.5-flash')
            prompt = """
            Bạn là trợ lý ảo OCR chuyên nghiệp. Hãy đọc văn bản trong hình ảnh này.
            Trích xuất và trả về kết quả dưới dạng JSON thuần túy (không markdown) với các trường:
            - so_hop_dong: Số hợp đồng hoặc số văn bản (string)
            - ngay_ky: Ngày ký kết (Format: YYYY-MM-DD, nếu không có lấy ngày hiện tại)
            - gia_tri: Tổng giá trị tiền tệ (số thực, loại bỏ dấu phẩy/chấm phân cách, chỉ lấy con số)
            - noi_dung: Tóm tắt nội dung chính trong 1-2 câu tiếng Việt
            - ten_khach_hang: Tên đại diện bên A (Khách hàng/Đối tác) nếu có
            - ten_nhan_vien: Tên đại diện bên B (Nhân viên công ty) nếu có
            """
            
            # Gửi request
            response = model.generate_content([
                {'mime_type': 'image/jpeg', 'data': image_data}, 
                prompt
            ])
            
            # Parse JSON
            result_text = response.text.strip()
            
            # Làm sạch
            if result_text.startswith("```json"):
                result_text = result_text[7:]
            elif result_text.startswith("```"):
                result_text = result_text[3:]
            if result_text.endswith("```"):
                result_text = result_text[:-3]
                
            data = json.loads(result_text.strip())
            
            # Lưu JSON để hiển thị
            self.ai_result_json = json.dumps(data, indent=2, ensure_ascii=False)
            
            # Lưu các trường đã trích xuất
            self.extracted_name = data.get('so_hop_dong', 'Chưa xác định')
            self.extracted_date = data.get('ngay_ky', fields.Date.today())
            self.extracted_value = float(data.get('gia_tri', 0)) if data.get('gia_tri') else 0.0
            self.extracted_content = data.get('noi_dung', '')
            
            # Tự động tìm khách hàng
            if data.get('ten_khach_hang'):
                partner = self._find_partner_by_name(data['ten_khach_hang'])
                if partner:
                    self.suggested_partner_id = partner.id
            
            # Tự động tìm nhân viên
            if data.get('ten_nhan_vien'):
                employee = self._find_employee_by_name(data['ten_nhan_vien'])
                if employee:
                    self.suggested_employee_id = employee.id
            
            return {
                'type': 'ir.actions.do_nothing',
            }
            
        except json.JSONDecodeError as e:
            raise UserError(f"Lỗi parse JSON từ AI: {str(e)}\\nResponse: {result_text}")
        except Exception as e:
            _logger.error(f"Lỗi AI extraction: {str(e)}", exc_info=True)
            raise UserError(f"Lỗi khi xử lý AI: {str(e)}")
    
    def action_create_document(self):
        """
        Bước 2: Tạo bản ghi văn bản từ kết quả AI
        """
        self.ensure_one()
        
        if not self.extracted_name:
            raise UserError("Vui lòng bấm 'AI Magic Scan' trước khi tạo văn bản!")
        
        # Ưu tiên: Người dùng chọn thủ công > AI gợi ý
        partner_id = self.manual_partner_id.id or self.suggested_partner_id.id
        employee_id = self.manual_employee_id.id or self.suggested_employee_id.id
        
        if not partner_id:
            raise UserError("Không tìm thấy khách hàng! Vui lòng chọn thủ công.")
        
        if not employee_id:
            raise UserError("Không tìm thấy nhân viên! Vui lòng chọn thủ công.")
        
        # Tạo bản ghi
        van_ban = self.env['quan.ly.van.ban'].create({
            'name': self.extracted_name,
            'partner_id': partner_id,
            'employee_id': employee_id,
            'document_file': self.document_file,
            'ten_file': self.filename,
            'document_type': self.document_type,
            'ngay_ky': self.extracted_date,
            'value': self.extracted_value,
            'noi_dung_tom_tat': self.extracted_content,
            'status': 'nhap',
        })
        
        # Mở form văn bản vừa tạo
        return {
            'name': 'Văn bản vừa tạo',
            'type': 'ir.actions.act_window',
            'res_model': 'quan.ly.van.ban',
            'res_id': van_ban.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def _find_partner_by_name(self, name):
        """Tìm khách hàng theo tên"""
        if not name:
            return None
        partner = self.env['res.partner'].search([('name', '=ilike', name)], limit=1)
        if not partner:
            partner = self.env['res.partner'].search([('name', 'ilike', name)], limit=1)
        return partner
    
    def _find_employee_by_name(self, name):
        """Tìm nhân viên theo tên"""
        if not name:
            return None
        employee = self.env['nhan_vien'].search([('name', '=ilike', name)], limit=1)
        if not employee:
            employee = self.env['nhan_vien'].search([('name', 'ilike', name)], limit=1)
        return employee
