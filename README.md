# Micro-Watermark
watermark tools for microtronic.biz

## เปิดหน้าต่าง GUI

เก็บ `watermark_gui.py` และ `watermark.py` ไว้ในโฟลเดอร์เดียวกัน จากนั้นเปิด Terminal ในโฟลเดอร์นี้

```bash
python -m pip install pillow numpy
python watermark_gui.py
```

หากต้องการลากไฟล์มาวางในรายการภาพ ให้ติดตั้งส่วนเสริมแล้วเปิดหน้าต่างใหม่

```bash
python -m pip install tkinterdnd2
```

บน Linux อาจต้องใช้ `python3` และติดตั้ง Tkinter ผ่านตัวจัดการแพ็กเกจของระบบ เช่น `sudo apt install python3-tk` บน Ubuntu/Debian ส่วน Windows และ macOS มักมี Tkinter มากับ Python

กด **เพิ่มภาพ** เพื่อเลือกหลายไฟล์ เลือกภาพในรายการเพื่อดูตัวอย่าง ปรับความแรงและเลือกโฟลเดอร์ผลลัพธ์ แล้วกด **ฝังลายน้ำทั้งหมด** ผลลัพธ์จะเป็น PNG และมีชื่อใหม่โดยเก็บต้นฉบับไว้ เลือก **ผลลัพธ์** เพื่อดูภาพที่สร้างแล้ว

หากต้องการตรวจ ให้เพิ่มไฟล์ที่ต้องการตรวจแล้วกด **ตรวจทั้งหมด** หน้าต่างจะแสดงผลรายไฟล์

สคริปต์ `watermark.py` ฝังข้อความเป็นข้อมูลในพิกเซลด้วย DCT และตรวจหาข้อความที่ฝังไว้ ภาพจะไม่มีข้อความที่มองเห็นได้ชัด

## ติดตั้ง

ต้องมี Python 3 และติดตั้งไลบรารีด้วยคำสั่ง

```bash
python3 -m venv .venv

source .venv/bin/activate

python -m pip install pillow numpy

python3 watermark_gui.py
```

หากขึ้นว่าไม่มี tkinter ให้ติดตั้งเพิ่ม

```bash
sudo apt install python3-tk python3-venv
```

ครั้งถัดไปเปิด GUI ด้วย

```bash
source .venv/bin/activate

python3 watermark_gui.py
```

บน Linux อาจต้องใช้ `python3` แทน `python`

## ฝังลายน้ำ

เปิด Terminal ในโฟลเดอร์ที่มีสคริปต์ แล้วใช้คำสั่ง

```bash
python watermark.py embed original.jpg watermarked.jpg
```

ใช้ไฟล์ PNG เป็นผลลัพธ์ได้ด้วย เช่น `watermarked.png` โดยระบุชื่อไฟล์ต้นทางและปลายทางคนละชื่อ หากไฟล์อยู่คนละโฟลเดอร์ให้ใช้พาธเต็มหรือพาธสัมพัทธ์

ปรับความแรงได้ เช่น

```bash
python watermark.py embed original.jpg watermarked.jpg --strength 40
```

ค่าเริ่มต้นคือ 32 ค่าสูงอาจทำให้ภาพเปลี่ยนมากขึ้น

## ตรวจลายน้ำ

```bash
python watermark.py verify watermarked.jpg
```

หากตรวจพบจะแสดง `Detected: Microtronic.Biz` หากตรวจไม่ได้จะแสดง `Watermark not verified`

## ข้อจำกัด

ภาพต้องมีบล็อกขนาด 8×8 อย่างน้อย 152 บล็อก (เช่น 128×80 พิกเซล) ภาพใหญ่จะมีพื้นที่สำหรับฝังข้อมูลซ้ำมากกว่า การย่อ ขยาย หมุน ครอป หรือบีบอัดหนักอาจทำให้ตรวจไม่ได้ ลายน้ำไม่ป้องกันการคัดลอกและไม่ยืนยันความเป็นเจ้าของได้เพียงอย่างเดียว ควรเก็บไฟล์ต้นฉบับและหลักฐานการสร้างงานไว้ด้วย

สคริปต์ไม่เก็บข้อมูลเมตาของภาพเดิมในไฟล์ผลลัพธ์ ควรเก็บต้นฉบับไว้เสมอ
