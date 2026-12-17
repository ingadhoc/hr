def migrate(cr, version):
    # bases that already had the module kept splitting time off by month
    cr.execute("UPDATE res_company SET leave_split_by_month = TRUE")
