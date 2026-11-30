import importlib
import os
import pkgutil
from .LoginPage import LoginPage
from .NavigationPage import NavigationPage
from .EmployeeRecordsPage import EmployeeRecordsPage
from .TimeTrackingPage import TimeTrackingPage
from .SalaryOvertimePage import SalaryOvertimePage
from .PayrollGenerationPage import PayrollGenerationPage

package_dir = os.path.dirname(__file__)
for _, module_name, _ in pkgutil.iter_modules([package_dir]):
    full_module_name = f"{__name__}.{module_name}"
    module = importlib.import_module(full_module_name)
    globals()[module_name] = module
    attrs = getattr(module, '__all__', [attr for attr in dir(module) if not attr.startswith('_')])
    for attr in attrs:
        globals()[attr] = getattr(module, attr)
