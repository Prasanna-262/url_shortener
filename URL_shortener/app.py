import os
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import string
import random

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_key_for_testing')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///urls.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database 
db = SQLAlchemy(app) 

# URL model
class URL(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.String(500), nullable=False)
    short_id = db.Column(db.String(10), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    access_count = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f'<URL {self.short_id}>'

# Create the database tables
with app.app_context():
    db.create_all()

# Function to generate a random short ID
def generate_short_id(length=6, max_retries=5):
    chars = string.ascii_letters + string.digits
    
    for _ in range(max_retries):
        short_id = ''.join(random.choice(chars) for _ in range(length))
        if not URL.query.filter_by(short_id=short_id).first():
            return short_id
    
    # If all attempts fail, try increasing length
    return generate_short_id(length + 1)


# Routes
@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        original_url = request.form['url']
        
        # Basic validation
        if not original_url:
            flash('Please enter a URL to shorten', 'error')
            return redirect(url_for('index'))
        
        # Check if URL already exists in database
        existing_url = URL.query.filter_by(original_url=original_url).first()
        if existing_url:
            short_url = request.host_url + existing_url.short_id
            return render_template('index.html', short_url=short_url)
        
        # Create a new short URL
        short_id = generate_short_id()
        new_url = URL(original_url=original_url, short_id=short_id)
        
        db.session.add(new_url)
        db.session.commit()
        
        short_url = request.host_url + short_id
        return render_template('index.html', short_url=short_url)
    
    return render_template('index.html')

@app.route('/<short_id>')
def redirect_to_url(short_id):
    # Look up the short_id in the database
    url_data = URL.query.filter_by(short_id=short_id).first_or_404()
    
    # Increment access count
    url_data.access_count += 1
    db.session.commit()
    
    # Redirect to the original URL
    return redirect(url_data.original_url)

@app.route('/stats/<short_id>')
def url_stats(short_id):
    # Get URL stats
    url_data = URL.query.filter_by(short_id=short_id).first_or_404()
    return render_template('stats.html', url=url_data, short_url=request.host_url + short_id)

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)