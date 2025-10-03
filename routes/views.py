from flask import Flask, Blueprint, app, render_template, request

views = Blueprint('views', __name__)

@views.route('/')
def home():
    return render_template('index.html')
@views.route('/admin')
def admin():
    return render_template('admin.html')