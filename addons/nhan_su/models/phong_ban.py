from odoo import models, fields, api
import re

class PhongBan(models.Model):
    _name = 'phong_ban'
    _description = 'Bảng chứa thông tin phòng ban'
    _order = 'ma_phong_ban'
    _rec_name = 'ten_phong_ban'

    ten_phong_ban = fields.Text("Tên phòng ban", required=True)
    ma_phong_ban = fields.Char("Mã phòng ban", readonly=True)
    
    # Nhân viên phụ (kiêm nhiệm)
    nhan_vien_ids = fields.Many2many(
        'nhan_vien', 
        'phong_ban_nhan_vien_rel', 
        'phong_ban_id', 
        'nhan_vien_id', 
        string="Nhân viên kiêm nhiệm"
    )
    
    # Tất cả nhân viên (cả chính lẫn phụ) - computed field
    all_nhan_vien_ids = fields.Many2many(
        'nhan_vien',
        string="Tất cả nhân viên",
        compute='_compute_all_nhan_vien',
        store=False,
        help="Bao gồm cả nhân viên chính và nhân viên kiêm nhiệm"
    )
    
    nhan_vien_count = fields.Integer(
        string="Số lượng nhân viên",
        compute='_compute_all_nhan_vien',
        store=False
    )
    
    def _compute_all_nhan_vien(self):
        """Tính toán tất cả nhân viên (chính + phụ)"""
        for record in self:
            # Tìm nhân viên có phong_ban_id trỏ đến phòng ban này (nhân viên chính)
            nhan_vien_chinh = self.env['nhan_vien'].search([
                ('phong_ban_id', '=', record.id)
            ])
            
            # Nhân viên kiêm nhiệm (từ Many2many)
            nhan_vien_phu = record.nhan_vien_ids
            
            # Gộp lại (loại trùng)
            all_nhan_vien = nhan_vien_chinh | nhan_vien_phu
            
            record.all_nhan_vien_ids = all_nhan_vien
            record.nhan_vien_count = len(all_nhan_vien)


    @api.onchange('ten_phong_ban')
    def _onchange_ten_phong_ban(self):
        """Tự động tạo mã phòng ban từ tên phòng ban"""
        if self.ten_phong_ban:
            # Loại bỏ khoảng trắng thừa và chuyển thành chữ hoa
            ten = self.ten_phong_ban.strip()
            
            # Tách các từ
            words = re.findall(r'\b\w+\b', ten)
            
            if len(words) == 1:
                # Nếu chỉ có 1 từ, lấy 2-3 ký tự đầu
                word = words[0].upper()
                if len(word) <= 3:
                    self.ma_phong_ban = word
                else:
                    self.ma_phong_ban = word[:3]
            else:
                # Nếu có nhiều từ, lấy chữ cái đầu của mỗi từ
                ma = ''.join([word[0].upper() for word in words if word])
                self.ma_phong_ban = ma