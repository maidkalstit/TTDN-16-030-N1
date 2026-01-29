# -*- coding: utf-8 -*-
# file: quan_ly_khach_hang/models/nguon_khach_hang.py

from odoo import models, fields, api


class CustomerSource(models.Model):
    """
    Model to track customer acquisition sources
    Examples: Facebook, Website, Referral, Cold Call, Trade Show, etc.
    """
    _name = 'customer.source'
    _description = 'Nguồn Khách hàng'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'
    
    # Fields
    name = fields.Char(
        string='Tên nguồn',
        required=True,
        tracking=True,
        help='Tên nguồn khách hàng (VD: Facebook, Website, Giới thiệu...)'
    )
    
    description = fields.Text(
        string='Mô tả',
        tracking=True,
        help='Thông tin chi tiết về nguồn khách hàng'
    )
    
    active = fields.Boolean(
        string='Hoạt động',
        default=True,
        help='Bỏ chọn để ẩn nguồn khách hàng mà không cần xóa'
    )
    
    customer_count = fields.Integer(
        string='Số khách hàng',
        compute='_compute_customer_count',
        help='Số lượng khách hàng từ nguồn này'
    )
    
    # SQL Constraints
    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'Tên nguồn khách hàng phải là duy nhất!'),
    ]
    
    # Computed Methods
    @api.depends('name')
    def _compute_customer_count(self):
        """Count customers from this source"""
        for record in self:
            record.customer_count = self.env['res.partner'].search_count([
                ('source_id', '=', record.id)
            ])
    
    # Actions
    def action_view_customers(self):
        """Open customers from this source"""
        self.ensure_one()
        return {
            'name': f'Khách hàng từ {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'res.partner',
            'view_mode': 'kanban,tree,form',
            'domain': [('source_id', '=', self.id)],
            'context': {'default_source_id': self.id},
        }
