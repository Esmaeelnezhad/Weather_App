# برنامه آب‌وهوا

یک برنامه‌ی دسکتاپ ساده با Python و Tkinter که وضعیت فعلی آب‌وهوای
شهرها را از OpenWeather دریافت می‌کند.

## قابلیت‌ها

- نمایش دما و توضیح وضعیت هوا
- تغییر رنگ رابط بر اساس گروه وضعیت هوا
- دریافت اطلاعات بدون متوقف‌شدن رابط کاربری
- مدیریت خطاهای شبکه و پاسخ‌های نامعتبر
- اجرای جست‌وجو با دکمه یا کلید Enter

## نصب و اجرا

```bash
git clone https://github.com/Esmaeelnezhad/Weather_App.git
cd Weather_App
pip install -r requirements.txt
```

فایل `API_Key.example.txt` را با نام `API_Key.txt` کپی و مقدار داخل آن را
با کلید OpenWeather خود جایگزین کنید. به‌جای فایل می‌توانید متغیر محیطی
`OPENWEATHER_API_KEY` را تنظیم کنید.

سپس برنامه را اجرا کنید:

```bash
python App.py
```

## اجرای تست‌ها

```bash
python -m unittest -v
```
