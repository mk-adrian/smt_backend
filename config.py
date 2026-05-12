import os


class Config:
    DB_HOST = os.getenv("DB_HOST", "mysql-omkadrian.alwaysdata.net")
    DB_USER = os.getenv("DB_USER", "omkadrian")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "Modcom1234")
    DB_NAME = os.getenv("DB_NAME", "omkadrian_smt")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
