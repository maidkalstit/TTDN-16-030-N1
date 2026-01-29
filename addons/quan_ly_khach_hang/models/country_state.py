# -*- coding: utf-8 -*-
from odoo import models, fields, api


class CountryState(models.Model):
    """
    Inherit res.country.state to add active field and smart logic
    """
    _inherit = 'res.country.state'
    
    # Add active field for archiving states
    active = fields.Boolean(
        string='Đang hoạt động',
        default=True,
        help='Bỏ chọn để ẩn tỉnh/thành phố này khỏi danh sách'
    )

