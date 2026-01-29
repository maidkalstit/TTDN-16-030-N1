# -*- coding: utf-8 -*-
# file: quan_ly_khach_hang/models/khach_hang.py

from odoo import models, fields, api


class ResPartner(models.Model):
    """
    Inherit res.partner to add customer-specific fields
    """
    _inherit = 'res.partner'
    
    # Account Manager - Employee responsible for this customer
    account_manager_id = fields.Many2one(
        comodel_name='nhan_vien',
        string='Nhân viên phụ trách',
        tracking=True,
        help='The employee responsible for this client'
    )    
    potential_score = fields.Integer(
        string='Tiềm năng',
        compute='_compute_potential_score',
        store=True,
        tracking=True,
        help='Điểm tự động (0-100) dựa trên độ hoàn thiện hồ sơ: Email, Phone, VAT, Avatar'
    )
    
    main_industry = fields.Char(
        string='Lĩnh vực kinh doanh',
        tracking=True,
        help='Ngành nghề/lĩnh vực kinh doanh chính của khách hàng (B2B)'
    )
    
    source_id = fields.Many2one(
        comodel_name='customer.source',
        string='Nguồn khách hàng',
        tracking=True,
        help='Nguồn tiếp cận khách hàng (Facebook, Website, Giới thiệu...)'
    )
    
   
    # ===== INTELLIGENT SCORING METHODS =====
    @api.depends('email', 'phone', 'vat', 'image_1920')
    def _compute_potential_score(self):
        """Auto-calculate potential score based on profile completeness
        
        Scoring Algorithm:
        - Email: +25 points
        - Phone: +25 points
        - VAT/Tax ID: +25 points
        - Avatar (image_1920): +25 points
        Total: 0-100 points
        """
        for record in self:
            score = 0
            
            if record.email:
                score += 25
            if record.phone:
                score += 25
            if record.vat:
                score += 25
            if record.image_1920:
                score += 25
            
            record.potential_score = score
    
    
    # Auto-fill logic
    @api.onchange('parent_id')
    def _onchange_parent_id(self):
        """Auto-fill address, phone, and VAT from parent company"""
        if self.parent_id and self.parent_id.is_company:
            # Only fill if current fields are empty
            if not self.street:
                self.street = self.parent_id.street
            if not self.street2:
                self.street2 = self.parent_id.street2
            if not self.city:
                self.city = self.parent_id.city
            if not self.state_id:
                self.state_id = self.parent_id.state_id
            if not self.zip:
                self.zip = self.parent_id.zip
            if not self.country_id:
                self.country_id = self.parent_id.country_id
            if not self.phone:
                self.phone = self.parent_id.phone
            if not self.vat:
                self.vat = self.parent_id.vat
    
    @api.onchange('state_id')
    def _onchange_state_id(self):
        """Auto-fill zip code based on Vietnamese state"""
        if self.state_id and not self.zip:
            # Map Vietnamese states to zip codes
            state_zip_mapping = {
                'Hà Nội': '100000',
                'Hanoi': '100000',
                'Thành phố Hồ Chí Minh': '700000',
                'Ho Chi Minh City': '700000',
                'Đà Nẵng': '550000',
                'Da Nang': '550000',
                'Hải Phòng': '180000',
                'Hai Phong': '180000',
                'Cần Thơ': '900000',
                'Can Tho': '900000',
            }
            
            # Try to match by state name
            state_name = self.state_id.name
            for state_key, zip_code in state_zip_mapping.items():
                if state_key.lower() in state_name.lower():
                    self.zip = zip_code
                    break

    _sql_constraints = [
        ('email_uniq', 'unique(email)', 'Email này đã tồn tại trong hệ thống!'),
        ('phone_uniq', 'unique(phone)', 'Số điện thoại này đã được đăng ký!'),
    ]