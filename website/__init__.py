from flask import Flask
from dotenv import load_dotenv
import os
from init_db import  close_db
def create_app():
    app = Flask(__name__)

    load_dotenv()
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')

    # from routes.auth import auth
    from routes.admin import admin
    from routes.views import views
    
    app.register_blueprint(views, url_prefix='/')   
    # app.register_blueprint(auth, url_prefix='/api/auth')
    app.register_blueprint(admin, url_prefix='/api/admin')
  
  #error handlers
    @app.errorhandler(404)
    def not_found(e):
        return {"success": False, "message": "Resource not found"}, 404

    
    @app.errorhandler(405)
    def method_not_allowed(e):
        return {"success": False, "message": "Method not allowed"}, 405
    @app.errorhandler(500)
    def internal_error(e):
        return {"success": False, "message": "Internal server error"}, 500
    
    #teardown db
    @app.teardown_appcontext
    def teardown_db(exception):
        close_db()
        
    return app