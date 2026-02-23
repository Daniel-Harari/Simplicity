from db.base import base, engine


if __name__ == '__main__':
    base.metadata.create_all(bind=engine)