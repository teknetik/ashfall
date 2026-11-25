"""Mean colour and texture of boxes on rectified frames (panel units at SCALE px per unit), with ImageMagick.

  python3 sample.py SCALE FRAME.png LABEL:x0:y0:x1:y1 [...]
Prints hex of the mean, luma (Rec. 601) and the luma standard deviation x 255 (texture showing through).
"""
import subprocess
import sys


def main():
    s = float(sys.argv[1])
    frame = sys.argv[2]
    for arg in sys.argv[3:]:
        label, x0, y0, x1, y1 = arg.rsplit(':', 4)
        x0, y0, x1, y1 = (float(v) * s for v in (x0, y0, x1, y1))
        geo = '%dx%d+%d+%d' % (round(x1 - x0), round(y1 - y0), round(x0), round(y0))
        fmt = '%[fx:mean.r*255] %[fx:mean.g*255] %[fx:mean.b*255]'
        r = subprocess.run(['magick', frame, '-crop', geo, '+repage', '-format', fmt, 'info:'],
                           capture_output=True, text=True, check=True)
        rgb = [float(v) for v in r.stdout.split()]
        g = subprocess.run(['magick', frame, '-crop', geo, '+repage', '-colorspace', 'Gray', '-format',
                            '%[fx:standard_deviation*255]', 'info:'], capture_output=True, text=True, check=True)
        luma = .299 * rgb[0] + .587 * rgb[1] + .114 * rgb[2]
        print('%-22s #%02x%02x%02x  luma %5.1f  sd %5.1f' % (label, round(rgb[0]), round(rgb[1]), round(rgb[2]), luma,
                                                          float(g.stdout)))


if __name__ == '__main__':
    main()
