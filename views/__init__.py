"""
Paket halaman (views) Aplikasi Analisis & Kalkulator PDRB.
Setiap halaman dipisah menjadi file terpisah agar mudah dipantau dan diubah:
- panduan_view.py          : Panduan & kamus istilah PDRB
- sektor_grid_view.py      : Beranda grid kategori sektor (Level 0)
- sektor_detail_view.py    : Detail 1 sektor & gabungan subsektornya (Level 1)
- subsektor_detail_view.py : Detail 1 subsektor di dalam sektor (Level 2)
- makro_view.py            : Ringkasan makro PDRB & peringkat sektor
- compare_view.py          : Bandingkan 2 dataset secara visual berdampingan
- input_view.py            : Unggah CSV/Excel, tarik data eksternal, & kalkulator ADHB/ADHK
- export_view.py           : Export laporan Excel & validasi audit matematika
"""

from views.compare_view import render_compare
from views.export_view import render_export
from views.input_view import render_input
from views.makro_view import render_makro
from views.panduan_view import render_panduan
from views.sektor_detail_view import render_sektor_detail
from views.sektor_grid_view import render_sektor_grid
from views.subsektor_detail_view import render_subsektor_detail

__all__ = [
    "render_compare",
    "render_export",
    "render_input",
    "render_makro",
    "render_panduan",
    "render_sektor_detail",
    "render_sektor_grid",
    "render_subsektor_detail",
]
