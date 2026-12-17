##############################################################################
#
#    Copyright (C) 2024  ADHOC SA  (http://www.adhoc.com.ar)
#    All Rights Reserved.
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
{
    "name": "Holidays UX",
    "version": "20.0.1.1.0",
    "category": "Human Resources",
    "sequence": 14,
    "summary": "Split time off records by month",
    "author": "ADHOC SA",
    "website": "www.adhoc.com.ar",
    "license": "AGPL-3",
    "images": [],
    "depends": [
        "hr_holidays",
    ],
    "data": [
        "views/res_config_settings_views.xml",
        "data/ir_actions_server.xml",
        "views/hr_work_entry_type_views.xml",
        "views/hr_leave_views.xml",
    ],
    "demo": [],
    "installable": True,
    "auto_install": True,
    "application": False,
}
