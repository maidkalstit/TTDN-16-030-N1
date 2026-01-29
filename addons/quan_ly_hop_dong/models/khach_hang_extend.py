# File: quan_ly_hop_dong/models/khach_hang_extend.py
from odoo import models, fields, api

class ResPartnerExtension(models.Model):
    _inherit = 'res.partner'  # Kế thừa để đắp thêm thịt
    
    # Hạng thành viên (Logic xếp hạng)
    customer_rank_level = fields.Selection(
        selection=[
            ('bronze', 'Bronze'),
            ('silver', 'Silver'),
            ('gold', 'Gold'),
            ('platinum', 'Platinum'),
            ('diamond', 'Diamond'),
        ],
        string='Hạng thành viên',
        compute='_compute_customer_ranking',
        store=True,
        tracking=True
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        default=lambda self: self.env.company.currency_id
    )
    
    # Liên kết Hợp đồng (Đây là chìa khóa!)
    contract_ids = fields.One2many(
        'quan.ly.van.ban',
        'partner_id',
        string='Hợp đồng liên quan'
    )
    
    total_contract_value = fields.Monetary(
        string='Tổng giá trị hợp đồng',
        currency_field='currency_id',
        compute='_compute_total_contract_value',
        store=True,
        tracking=True
    )
    
    # === LOGIC TÍNH TOÁN (CẮT SANG) ===
    
    @api.depends('contract_ids.status', 'contract_ids.value')
    def _compute_total_contract_value(self):
        for record in self:
            valid_contracts = record.contract_ids.filtered(
                lambda c: c.status in ['hieu_luc', 'da_thanh_ly']
            )
            record.total_contract_value = sum(valid_contracts.mapped('value'))
            # Trigger lại tính hạng
            record._compute_customer_ranking()

    @api.depends('total_contract_value')
    def _compute_customer_ranking(self):
        for record in self:
            value = record.total_contract_value
            if value >= 1000000000: record.customer_rank_level = 'diamond'
            elif value >= 500000000: record.customer_rank_level = 'platinum'
            elif value >= 200000000: record.customer_rank_level = 'gold'
            elif value >= 50000000: record.customer_rank_level = 'silver'
            else: record.customer_rank_level = 'bronze'