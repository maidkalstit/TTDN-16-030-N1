# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ChucVu(models.Model):
    _name = 'chuc_vu'
    _description = 'Chức vụ'
    _rec_name = 'name'

    name = fields.Char('Tên chức vụ', required=True)
    ma_chuc_vu = fields.Char('Mã chức vụ', readonly=True)
    mo_ta = fields.Text('Mô tả công việc')
    phong_ban_id = fields.Many2one('phong_ban', string='Phòng ban', required=True, ondelete='cascade')

    @api.onchange('phong_ban_id')
    def _onchange_phong_ban_id(self):
        """Tự động tạo mã chức vụ khi chọn phòng ban"""
        if self.phong_ban_id:
            # Lấy mã phòng ban
            ma_phong_ban = self.phong_ban_id.ma_phong_ban or 'PB'
            
            # Đếm số lượng chức vụ hiện có trong phòng ban này
            count = self.env['chuc_vu'].search_count([
                ('phong_ban_id', '=', self.phong_ban_id.id)
            ])
            
            # Tạo mã chức vụ theo format: [MA_PHONG_BAN]-CV-[STT 3 chữ số]
            sequence_number = count + 1
            self.ma_chuc_vu = f"{ma_phong_ban}-CV-{sequence_number:03d}"