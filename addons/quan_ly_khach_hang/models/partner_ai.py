# -*- coding: utf-8 -*-
import base64
import json
import logging
from odoo import models, fields, api, _

# Import Google Gemini
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None

_logger = logging.getLogger(__name__)

class ResPartnerAI(models.Model):
    _inherit = 'res.partner'

    # === AI FIELDS ===
    ai_image_card = fields.Binary(
        string="Ảnh danh thiếp", 
        attachment=True,
        help="Upload ảnh danh thiếp để AI tự động trích xuất thông tin"
    )
    ai_card_filename = fields.Char(string="Tên file ảnh")

    # === LOGIC TỰ ĐỘNG CHẠY KHI UP ẢNH (ONCHANGE) ===
    # Không dùng Button Action nữa để tránh lỗi bắt buộc lưu tên
    @api.onchange('ai_image_card')
    def _onchange_ai_image_card(self):
        """Tự động gọi Gemini và KIỂM TRA TRÙNG LẶP"""
        if not self.ai_image_card:
            return

        # ... (Đoạn kiểm tra API Key và Thư viện giữ nguyên) ...
        if not genai: return
        api_key = self.env['ir.config_parameter'].sudo().get_param('gemini.api_key')
        if not api_key: return

        try:
            client = genai.Client(api_key=api_key)
            image_data = base64.b64decode(self.ai_image_card)

            # Prompt giữ nguyên
            prompt = """Trích xuất thông tin JSON: name, job_title, email, phone, website, address, vat."""
            
            # ... (Phần gọi API giữ nguyên) ...
            
            # --- START: LOGIC MỚI ---
            data = json.loads(response.text)
            
            # 🛑 BƯỚC KIỂM TRA TRÙNG LẶP (DUPLICATE CHECK) 🛑
            domain = []
            msg_duplicate = []
            
            # 1. Check trùng Email
            if data.get('email'):
                exist_email = self.env['res.partner'].search([
                    ('email', '=', data['email']),
                    ('id', '!=', self.id or False) # Trừ chính nó ra (trường hợp đang edit)
                ], limit=1)
                if exist_email:
                    msg_duplicate.append(f"- Email '{data['email']}' đã thuộc về khách hàng: {exist_email.name}")

            # 2. Check trùng Số điện thoại
            if data.get('phone'):
                exist_phone = self.env['res.partner'].search([
                    ('phone', '=', data['phone']),
                    ('id', '!=', self.id or False)
                ], limit=1)
                if exist_phone:
                    msg_duplicate.append(f"- SĐT '{data['phone']}' đã thuộc về khách hàng: {exist_phone.name}")

            # 3. Nếu phát hiện trùng -> CẢNH BÁO NGAY
            if msg_duplicate:
                # Xóa ảnh vừa up để tránh việc người dùng cố tình lưu
                self.ai_image_card = False 
                return {
                    'warning': {
                        'title': '🛑 CẢNH BÁO: KHÁCH HÀNG ĐÃ TỒN TẠI!',
                        'message': "Hệ thống phát hiện thông tin trùng lặp:\n\n" + 
                                   "\n".join(msg_duplicate) + 
                                   "\n\nVui lòng kiểm tra lại hoặc cập nhật khách hàng cũ thay vì tạo mới!"
                    }
                }
            # --- END: LOGIC MỚI ---

            # Nếu không trùng thì điền dữ liệu như bình thường
            if data.get('name'): self.name = data['name']
            if data.get('email'): self.email = data['email']
            if data.get('phone'): self.phone = data['phone']
            # ... (các trường khác giữ nguyên) ...

            return {
                'warning': {
                    'title': 'AI Scan Thành công',
                    'message': f"Đã trích xuất dữ liệu mới cho: {data.get('name')}"
                }
            }

        except Exception as e:
            _logger.error(f"AI Scan Error: {str(e)}")
        """Tự động gọi Gemini khi người dùng chọn ảnh"""
        if not self.ai_image_card:
            return

        # 1. Kiểm tra thư viện
        if not genai:
            return {
                'warning': {
                    'title': 'Thiếu thư viện',
                    'message': 'Chưa cài đặt google-genai. Vui lòng chạy: pip install google-genai'
                }
            }

        # 2. Lấy API Key
        api_key = self.env['ir.config_parameter'].sudo().get_param('gemini.api_key')
        if not api_key:
            return {
                'warning': {
                    'title': 'Thiếu API Key',
                    'message': 'Vui lòng cấu hình Gemini API Key trong Settings.'
                }
            }

        try:
            # 3. Gửi ảnh cho Gemini
            client = genai.Client(api_key=api_key)
            image_data = base64.b64decode(self.ai_image_card)

            prompt = """
            Trích xuất thông tin từ danh thiếp này và trả về JSON:
            - name: Tên người hoặc tên công ty
            - job_title: Chức vụ
            - email: Email
            - phone: Số điện thoại (ưu tiên di động)
            - website: Website
            - address: Địa chỉ đầy đủ (bao gồm đường, quận/huyện, tỉnh/thành phố)
            - vat: Mã số thuế (nếu có)
            
            Chỉ trả về JSON thuần túy.
            """

            # Cấu hình JSON Output
            response_schema = types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "name": types.Schema(type=types.Type.STRING),
                    "job_title": types.Schema(type=types.Type.STRING),
                    "email": types.Schema(type=types.Type.STRING),
                    "phone": types.Schema(type=types.Type.STRING),
                    "website": types.Schema(type=types.Type.STRING),
                    "address": types.Schema(type=types.Type.STRING),
                    "vat": types.Schema(type=types.Type.STRING),
                },
                required=["name"]
            )

            response = client.models.generate_content(
                model='gemini-flash-latest', # Hoặc gemini-1.5-flash
                contents=[prompt, types.Part.from_bytes(data=image_data, mime_type='image/jpeg')],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema
                )
            )

            # 4. Parse dữ liệu và điền vào form (Trên giao diện, chưa lưu DB)
            data = json.loads(response.text)
            
            # Điền dữ liệu trực tiếp vào các trường
            if data.get('name'): self.name = data['name']
            if data.get('job_title'): self.function = data['job_title']
            if data.get('email'): self.email = data['email']
            if data.get('phone'): self.phone = data['phone']
            if data.get('website'): self.website = data['website']
            if data.get('vat'): self.vat = data['vat']
            
            # Xử lý địa chỉ thông minh
            if data.get('address'): 
                self.street = data['address']
                # Tự động đồng bộ ảnh danh thiếp sang avatar
                self.image_1920 = self.ai_image_card

            # Thông báo nhỏ góc màn hình
            return {
                'warning': {
                    'title': 'AI Scan Thành công',
                    'message': f"Đã tìm thấy: {data.get('name')}"
                }
            }

        except Exception as e:
            _logger.error(f"AI Scan Error: {str(e)}")
            return {
                'warning': {
                    'title': 'Lỗi AI Scan',
                    'message': f"Không thể xử lý ảnh: {str(e)}"
                }
            }