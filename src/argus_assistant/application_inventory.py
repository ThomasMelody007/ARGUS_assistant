"""Read-only Windows uninstall registry inventory; does not read or execute commands."""
import sys

UNINSTALL=r'Software\Microsoft\Windows\CurrentVersion\Uninstall'


def installed_apps(limit=500, registry=None):
    if type(limit) is not int or not 1<=limit<=1000:
        raise ValueError('Invalid application limit')
    if registry is None:
        if sys.platform!='win32': raise RuntimeError('Windows application inventory unavailable')
        import winreg as registry
    rows={}
    scanned=0
    bounded=False
    for root in (registry.HKEY_CURRENT_USER,registry.HKEY_LOCAL_MACHINE):
        for view in (registry.KEY_WOW64_64KEY,registry.KEY_WOW64_32KEY):
            try:
                with registry.OpenKey(root,UNINSTALL,0,registry.KEY_READ|view) as parent:
                    count=registry.QueryInfoKey(parent)[0]
                    for index in range(count):
                        scanned+=1
                        if scanned>10000:
                            bounded=True
                            return sorted(rows.values(),key=lambda r:r['name'].casefold())[:limit],True
                        try:
                            name=registry.EnumKey(parent,index)
                            with registry.OpenKey(parent,name,0,registry.KEY_READ|view) as key:
                                def read(field,default=''):
                                    try:return registry.QueryValueEx(key,field)[0]
                                    except OSError:return default
                                display=read('DisplayName')
                                if not isinstance(display,str) or not display.strip() or read('SystemComponent',0)==1:
                                    continue
                                version=read('DisplayVersion'); publisher=read('Publisher')
                                def clean(value,limit):
                                    return ' '.join(value.split())[:limit] if isinstance(value,str) else ''
                                entry={'name':clean(display,250), 'version':clean(version,120), 'publisher':clean(publisher,200)}
                                identity=tuple(v.casefold() for v in entry.values())
                                if len(rows)>=limit and identity not in rows:
                                    bounded=True
                                    continue
                                rows[identity]=entry
                        except OSError:
                            continue
            except OSError:
                continue
    return sorted(rows.values(),key=lambda r:r['name'].casefold()),bounded
