from flask import Flask, render_template, request, redirect, session
from deepface import DeepFace
import traceback
import os
import base64
import uuid
from datetime import datetime

from database import add_candidate, get_candidates, delete_candidate
from blockchain import Blockchain
from database import init_db, add_user, check_user


app = Flask(__name__)
app.secret_key = "secret123"

# Create required folders
os.makedirs("face_images", exist_ok=True)
os.makedirs("temp_faces", exist_ok=True)
os.makedirs("static/candidates", exist_ok=True)

# Initialize database
init_db()

# Initialize blockchain
blockchain = Blockchain()

# Track who voted
voted_users = []

# Store digital receipts
receipts = {}


# =========================================================
# HOME
# =========================================================

@app.route('/')
def home():
    return render_template('index.html')


# =========================================================
# REGISTER
# =========================================================

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        face_data = request.form.get("faceImage")

        if face_data:

            try:

                image_data = face_data.split(",")[1]
                image = base64.b64decode(image_data)

                os.makedirs("face_images", exist_ok=True)

                with open(
                    f"face_images/{username}.jpg",
                    "wb"
                ) as f:

                    f.write(image)

            except Exception as e:

                print("Face image saving error:", e)

                return "❌ Error while saving face image."

        add_user(username, password)

        return redirect('/login')

    return render_template('register.html')


# =========================================================
# LOGIN
# =========================================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        user = check_user(username, password)

        if user:

            session["user"] = username
            session["is_admin"] = False

            return redirect("/vote")

        else:

            return "Invalid Login"

    return render_template('login.html')


# =========================================================
# VOTE
# =========================================================

@app.route('/vote', methods=['GET', 'POST'])
def vote():

    # Check login
    if 'user' not in session:
        return redirect('/login')

    voter = session['user']

    # Check whether user already voted
    if voter in voted_users:
        return "❌ You already voted!"

    # =====================================================
    # POST - CAST VOTE
    # =====================================================

    if request.method == 'POST':

        candidate = request.form['candidate']

        face_data = request.form.get("faceImage")

        if not face_data:

            return "❌ Please capture your face before voting."

        # -------------------------------------------------
        # Convert captured face to image
        # -------------------------------------------------

        try:

            image_data = face_data.split(",")[1]

            image = base64.b64decode(image_data)

        except Exception:

            return "❌ Invalid face image."


        # -------------------------------------------------
        # Save captured face
        # -------------------------------------------------

        os.makedirs("temp_faces", exist_ok=True)

        temp_path = os.path.abspath(
            f"temp_faces/{voter}.jpg"
        )

        with open(temp_path, "wb") as f:

            f.write(image)


        # -------------------------------------------------
        # Registered face
        # -------------------------------------------------

        registered_face = os.path.abspath(
            f"face_images/{voter}.jpg"
        )

        print(
            "Registered Face:",
            registered_face
        )

        print(
            "Registered Face Exists:",
            os.path.exists(registered_face)
        )

        print(
            "Captured Face:",
            temp_path
        )

        print(
            "Captured Face Exists:",
            os.path.exists(temp_path)
        )


        # -------------------------------------------------
        # Check registered face
        # -------------------------------------------------

        if not os.path.exists(registered_face):

            return (
                "❌ Registered face not found.<br><br>"
                "Please register again and capture your face."
            )


        # -------------------------------------------------
        # DeepFace verification
        # -------------------------------------------------

        try:

            result = DeepFace.verify(

                img1_path=registered_face,

                img2_path=temp_path,

                enforce_detection=False

            )

            print(
                "DeepFace Result:",
                result
            )

        except Exception as e:

            print(
                "========== DEEPFACE ERROR =========="
            )

            traceback.print_exc()

            return (
                f"❌ Face verification error: {str(e)}"
            )


        # -------------------------------------------------
        # Check face verification
        # -------------------------------------------------

        if not result.get("verified", False):

            return (
                "❌ Face verification failed! "
                "You cannot vote."
            )


        # =================================================
        # CREATE BLOCKCHAIN VOTE
        # =================================================

        prev_block = blockchain.get_previous_block()

        new_block = blockchain.create_block(

            voter,

            candidate,

            prev_block['hash']

        )


        # =================================================
        # CREATE DIGITAL RECEIPT
        # =================================================

        receipt_id = (
            "SV-" +
            uuid.uuid4().hex[:10].upper()
        )


        receipt = {

            "receipt_id": receipt_id,

            "block_number": new_block["index"],

            "date_time": datetime.fromtimestamp(
                new_block["timestamp"]
            ).strftime(
                "%d-%m-%Y %I:%M:%S %p"
            ),

            "hash": new_block["hash"],

            "previous_hash": new_block["previous_hash"],

            "status": "Vote Recorded Successfully"

        }


        # -------------------------------------------------
        # Store receipt
        # -------------------------------------------------

        receipts[receipt_id] = receipt


        # -------------------------------------------------
        # Mark voter as voted
        # -------------------------------------------------

        voted_users.append(voter)


        # -------------------------------------------------
        # Store receipt ID in session
        # -------------------------------------------------

        session["receipt_id"] = receipt_id


        # -------------------------------------------------
        # Go to receipt
        # -------------------------------------------------

        return redirect(
            '/receipt/' + receipt_id
        )


    # =====================================================
    # GET - SHOW VOTING PAGE
    # =====================================================

    candidates = get_candidates()

    return render_template(
        'vote.html',
        candidates=candidates
    )


# =========================================================
# DIGITAL VOTE RECEIPT
# =========================================================

@app.route('/receipt/<receipt_id>')
def receipt_page(receipt_id):

    # User must be logged in
    if 'user' not in session:

        return redirect('/login')


    # Get receipt
    receipt = receipts.get(receipt_id)


    # Receipt doesn't exist
    if not receipt:

        return "❌ Receipt not found."


    # User can only access their own receipt
    if session.get("receipt_id") != receipt_id:

        return "❌ Unauthorized access."


    return render_template(

        'receipt.html',

        receipt=receipt

    )


# =========================================================
# RESULT
# =========================================================

@app.route('/result')
def result():

    votes = {}

    for block in blockchain.chain[1:]:

        candidate = block['candidate']

        votes[candidate] = (
            votes.get(candidate, 0) + 1
        )

    return render_template(
        'result.html',
        votes=votes
    )


# =========================================================
# ADMIN PANEL
# =========================================================

@app.route('/admin')
def admin():

    if not session.get("is_admin"):

        return redirect("/admin_login")

    return render_template(
        "admin.html",
        chain=blockchain.chain
    )


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route(
    '/admin_login',
    methods=['GET', 'POST']
)
def admin_login():

    if request.method == 'POST':

        username = request.form['username']

        password = request.form['password']


        if (
            username == "admin"
            and
            password == "admin123"
        ):

            session["user"] = "admin"

            session["is_admin"] = True

            return redirect("/admin")


        return "Invalid Admin Credentials"


    return render_template(
        "admin_login.html"
    )


# =========================================================
# ADD CANDIDATE
# =========================================================

@app.route(
    '/add_candidate',
    methods=['GET', 'POST']
)
def add_candidate_page():

    if not session.get("is_admin"):

        return redirect('/admin_login')


    if request.method == 'POST':

        name = request.form['name']

        symbol = request.form['symbol']

        photo_file = request.files.get('photo')

        photo = ""


        if (
            photo_file
            and
            photo_file.filename
        ):

            photo = photo_file.filename


            os.makedirs(
                "static/candidates",
                exist_ok=True
            )


            photo_file.save(

                os.path.join(
                    "static/candidates",
                    photo
                )

            )


            photo = (
                f"candidates/{photo}"
            )


        add_candidate(
            name,
            symbol,
            photo
        )


        return redirect(
            '/add_candidate'
        )


    candidates = get_candidates()


    return render_template(

        'add_candidate.html',

        candidates=candidates

    )


# =========================================================
# DELETE CANDIDATE
# =========================================================

@app.route(
    '/delete_candidate/<int:candidate_id>'
)
def delete_candidate_page(candidate_id):

    if not session.get("is_admin"):

        return redirect('/admin_login')


    delete_candidate(candidate_id)


    return redirect(
        '/add_candidate'
    )


# =========================================================
# ADMIN LOGOUT
# =========================================================

@app.route('/admin_logout')
def admin_logout():

    session.pop("user", None)

    session.pop("is_admin", None)

    return redirect(
        "/admin_login"
    )


# =========================================================
# CHECK BLOCKCHAIN VALIDITY
# =========================================================

@app.route('/check')
def check():

    valid = blockchain.is_chain_valid()

    return (
        f"Blockchain is "
        f"{'Valid' if valid else 'Tampered!'}"
    )


# =========================================================
# BLOCKCHAIN PAGE
# =========================================================

@app.route('/blockchain')
def blockchain_page():

    last_block = blockchain.get_last_block()

    valid = blockchain.is_chain_valid()


    return render_template(

        'blockchain.html',

        block=last_block,

        valid=valid

    )


# =========================================================
# LOGOUT
# =========================================================

@app.route('/logout')
def logout():

    session.clear()

    return redirect('/')


# =========================================================
# RUN APP
# =========================================================

if __name__ == '__main__':

    app.run(debug=True)