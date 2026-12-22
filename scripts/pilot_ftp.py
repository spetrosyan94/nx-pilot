import sys
"""Read DBI logs only from a paired LAN host. Does not start any server."""
from ftplib import FTP, error_perm
from ipaddress import IPv4Address, IPv4Network
import os
from pathlib import Path
import posixpath
import subprocess
from o2n_card import Card, CardError


def paired_host():
    client = sys.executable if getattr(sys,'frozen',False) else Path(__file__).resolve().parents[1]/'nx-pilot'
    ip = IPv4Address(subprocess.check_output([client,'find'],text=True,timeout=30).strip())
    if not any(ip in IPv4Network(x) for x in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        raise CardError('FTP needs a paired LAN address')
    return str(ip)


def connect(port):
    if not 1 <= port <= 65535:
        raise ValueError('Invalid FTP port')
    host = paired_host()
    ftp = FTP(timeout=15)
    try:
        ftp.connect(host,port)
        ftp.login(os.getenv('NX_PILOT_FTP_USER','anonymous'),os.getenv('NX_PILOT_FTP_PASS',''))
        ftp.set_pasv(True)
        return ftp
    except Exception:
        ftp.close()
        raise


class FtpLogs(Card):
    root_check = '/switch/ounce2nx/games'

    def __init__(self,port):
        self.entries = {}
        self.ftp = connect(port)
        try:
            for prefix in ('','/1: SD Card','/SD Card','/sdmc:'):
                try:
                    self.ftp.cwd(prefix+self.root_check)
                except error_perm as e:
                    if str(e).startswith('550'):
                        continue
                    raise
                self.prefix = prefix
                return
            raise CardError('No supported SD root for '+self.root_check)
        except Exception:
            self.close()
            raise

    def close(self):
        self.ftp.close()

    def list(self,path):
        if path not in self.entries:
            children = {}
            def parse(line):
                if line.startswith('total '):
                    return
                fields = line.split(None,8)
                if len(fields)!=9 or fields[0][0] not in 'd-' or not fields[4].isdigit():
                    raise CardError('Unsupported FTP listing')
                name = fields[8]
                if name in ('.','..'):
                    return
                if name in children or any(c in name for c in '/\\\r\n\0'):
                    raise CardError('Invalid FTP entry')
                children[name] = (fields[0][0]=='d',int(fields[4]))
            self.ftp.retrlines('LIST '+self.prefix+path,parse)
            self.entries[path]=children
        return sorted(self.entries[path])

    def _entry(self,path):
        parent,name=posixpath.split(path)
        if parent and parent!='/' and not self.is_dir(parent):
            return None
        self.list(parent or '/')
        return self.entries[parent or '/'].get(name)

    def exists(self,path):
        return self._entry(path) is not None

    def is_dir(self,path):
        item = self._entry(path)
        return bool(item and item[0])

    def size(self,path):
        item = self._entry(path)
        return item[1] if item and not item[0] else None

    def get(self,path,local):
        size = self.size(path)
        if size is None:
            raise CardError('Missing FTP file')
        with Path(local).open('xb') as output:
            def write(chunk):
                if output.tell()+len(chunk)>size:
                    raise CardError('FTP file changed during read')
                output.write(chunk)
            self.ftp.retrbinary('RETR '+self.prefix+path,write,blocksize=65536)
            if output.tell()!=size:
                raise CardError('Incomplete FTP read')
