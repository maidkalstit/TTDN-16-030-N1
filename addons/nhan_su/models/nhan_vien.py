from odoo import models, fields, api


class NhanVien(models.Model):
    _name = 'nhan_vien'
    _description = 'Bảng chứa thông tin nhân viên'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'ma_dinh_danh'

    name = fields.Char("Tên nhân viên")
    ma_dinh_danh = fields.Char("Mã định danh", required=True, unique=True)
    ngay_sinh = fields.Date("Ngày sinh")
    que_quan = fields.Char("Quê quán")
    email = fields.Char("Email")
    so_dien_thoai = fields.Char("Số điện thoại")
    so_bhxh = fields.Char("Số BHXH")
    dia_chi_thuong_tru = fields.Char("Địa chỉ thường trú")
    luong_co_ban = fields.Float("Lương cơ bản")
    
    # Phòng ban chính (Many2one) - để liên kết với chức vụ
    phong_ban_id = fields.Many2one(
        'phong_ban',
        string='Phòng ban chính',
        help='Phòng ban chính của nhân viên, liên kết với chức vụ'
    )
    
    chuc_vu_id = fields.Many2one(
        comodel_name='chuc_vu',
        string='Chức vụ'
    )
    
    # Các phòng ban khác (Many2many)
    phong_ban_ids = fields.Many2many(
        'phong_ban',
        'phong_ban_nhan_vien_rel',
        'nhan_vien_id',
        'phong_ban_id',
        string="Phòng ban khác"
    )
    # One2many relations
    lich_su_cong_tac_ids = fields.One2many(
        comodel_name='lich_su_cong_tac',
        inverse_name='nhan_vien_id',
        string='Lịch sử công tác'
    )
    chung_chi_ids = fields.One2many(
        comodel_name='chung_chi',
        inverse_name='nhan_vien_id',
        string='Chứng chỉ'
    )
    cham_cong_ids = fields.One2many(
        comodel_name='cham_cong',
        inverse_name='nhan_vien_id',
        string='Chấm công'
    )
    chu_ky_so = fields.Binary(string='Chữ ký số', attachment=True)
    chu_ky_filename = fields.Char('Tên file chữ ký')

    # === ONCHANGE METHODS ===
    @api.onchange('chuc_vu_id')
    def _onchange_chuc_vu_id(self):
        """Tự động set phòng ban chính khi chọn chức vụ"""
        if self.chuc_vu_id and self.chuc_vu_id.phong_ban_id:
            # Tự động gán phòng ban chính = phòng ban của chức vụ
            self.phong_ban_id = self.chuc_vu_id.phong_ban_id
    
    @api.onchange('phong_ban_id')
    def _onchange_phong_ban_id(self):
        """Xóa chức vụ nếu phòng ban chính thay đổi và không khớp"""
        if self.chuc_vu_id and self.chuc_vu_id.phong_ban_id:
            # Nếu phòng ban chính khác với phòng ban của chức vụ → xóa chức vụ
            if self.phong_ban_id != self.chuc_vu_id.phong_ban_id:
                self.chuc_vu_id = False

    
    @api.onchange('name', 'ngay_sinh')
    def _onchange_sinh_ma_dinh_danh(self):
        for rec in self:
            # Chỉ chạy khi CÓ CẢ Tên và Ngày sinh
            if rec.name and rec.ngay_sinh:
                
                # BƯỚC 1: Xử lý Tên (Lấy chữ cái đầu)
                # .strip() để cắt khoảng trắng thừa ở đầu/cuối
                # .split() sẽ tự động cắt bỏ khoảng trắng thừa ở giữa (vd: "Nguyễn    Văn" -> vẫn ra đúng)
                words = rec.name.strip().split()
                
                # Lấy chữ cái đầu, viết hoa
                initials = "".join([w[0].upper() for w in words])

                # BƯỚC 2: Xử lý Ngày sinh (Format ddmmyyyy)
                # strftime('%d%m%Y') sẽ biến ngày 2004-02-22 thành chuỗi '22022004'
                dob_str = rec.ngay_sinh.strftime('%d%m%Y')

                # BƯỚC 3: Gép lại và gán
                rec.ma_dinh_danh = f"{initials}{dob_str}"