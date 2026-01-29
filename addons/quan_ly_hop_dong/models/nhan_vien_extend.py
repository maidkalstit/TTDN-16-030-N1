# File: quan_ly_hop_dong/models/nhan_vien_extend.py
from odoo import models, fields, api

class NhanVienExtension(models.Model):
    _inherit = 'nhan_vien'  # <--- QUAN TRỌNG: Kế thừa để đắp thêm thịt vào xương
    
    # === CÁC TRƯỜNG VỪA CẮT TỪ FILE CŨ SANG ===
    
    hop_dong_ids = fields.One2many(
        'quan.ly.van.ban',
        'employee_id',
        string='Danh sách Hợp đồng'
    )
    
    hop_dong_count = fields.Integer(
        string='Số lượng văn bản',
        compute='_compute_hop_dong_count',
        store=True
    )
    
    # Mang cả currency_id sang đây để phục vụ tính doanh số
    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.company.currency_id
    )

    total_sales = fields.Monetary(
        string='Tổng doanh số',
        compute='_compute_total_sales',
        currency_field='currency_id',
        store=True,
        help='Tổng giá trị các hợp đồng nhân viên mang về'
    )

    # === COMPUTED METHODS (COPY SANG) ===
    @api.depends('hop_dong_ids')
    def _compute_hop_dong_count(self):
        for rec in self:
            rec.hop_dong_count = len(rec.hop_dong_ids)

    @api.depends('hop_dong_ids.status', 'hop_dong_ids.value')
    def _compute_total_sales(self):
        for rec in self:
            valid_contracts = rec.hop_dong_ids.filtered(
                lambda c: c.status in ['hieu_luc', 'da_thanh_ly']
            )
            rec.total_sales = sum(valid_contracts.mapped('value'))
            
    # === ACTION METHODS (COPY SANG) ===
    def action_view_hop_dong(self):
        self.ensure_one()
        return {
            'name': f'Hợp đồng của {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'quan.ly.van.ban',
            'view_mode': 'tree,form',
            'domain': [('employee_id', '=', self.id)],
            'context': {'default_employee_id': self.id}
        }