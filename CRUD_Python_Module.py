# Python Code for the CRUD Module

from pymongo import MongoClient 
from bson.objectid import ObjectId 
from pymongo.errors import PyMongoError

class AnimalShelter(object): 
    """ CRUD operations for Animal collection in MongoDB """ 

    def __init__(self, username, password): 
        # Initializing the MongoClient. This helps to access the MongoDB 
        # databases and collections. This is hard-wired to use the aac 
        # database, the animals collection, and the aac user. 
        # 
        # Connection Variables 
        # 
        USER = username 
        # Password changed to match created account for database
        PASS = password
        HOST = 'localhost' 
        PORT = 27017 
        DB = 'aac' 
        COL = 'animals' 
        # 
        # Initialize Connection
        # Updated error handling in case of a failed connection
        # 
        try:
            self.client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=5000) 
            self.database = self.client['%s' % (DB)] 
            self.collection = self.database['%s' % (COL)] 
        except PyMongoError as e:
            print(f"Connection Error; {e}")
   
    # Create method for the C in CRUD. 
    #
    # Inserts a new document into the MongoDb collection
    # Reworked provided code for better error handling while completing the insertion task
    # data variable is a dictionary of key/value pairs
    # Returns True if successful, False otherwise
    #
    def create(self, data):
        # Returns False if data is empty orincorrectly passed
        if data is None or not isinstance(data, dict):
            return False
        
        # Tries to insert the data variable into the collection
        try:
            result = self.collection.insert_one(data)
            
            # Verifies the document was inserted via checking for the inserted_id attribute from the MongoDB object created when inserted
            if result.inserted_id:
                return True
            else:
                return False
        
        # Throws error code if insertion fails
        except PyMongoError as e:
            print(f"Insert Failed: {e}")
            return False

    # Read Method for the R in CRUD
    #
    # Queries documents from the MongoDB collection
    # query variable is a dictionary of the search criteria
    # Returns a list of matching documents to the query or empty list otherwise
    # Uses the MongoDB cursor to traverse the collection to find matching documents
    #
    def read(self, query):
        # Returns empty list if query is not found or incorrectly passed
        if query is None or not isinstance(query, dict):
            return []
        
        # Tries running the query if possible the returns list of results
        try:
            cursor = self.collection.find(query)
            return list(cursor)
        
        # Throws error code if query fails & returns an empty list
        except PyMongoError as e:
            print(f"Read Failed: {e}")
            return []
    
    # Update Method for the U in CRUD
    #
    # Alters documents within the MongoDB collection
    # query variable is a dictionary of the search criteria
    # data variable is a dictionary for the updated infromation
    # Queries the collection for the document then updates the selected items
    #
    def update(self, query, data):
        # Returns 0 if query is not found or if query or data are incorrectly passed
        if query is None or not isinstance(query, dict) or not isinstance(data, dict):
            return 0

        # Tries updating any documents in the collection matching the search criteria & returns the number of modified documents
        try:
            result = self.collection.update_many(
                query, {"$set": data}
            )
            return result.modified_count
        
        # Throws error code if update event fails & returns 0 
        except PyMongoError as e:
            print(f"Update Failed: {e}")
            return 0
    
    # Delete Method for the D in CRUD
    #
    # Queries the MongoDB collection and removes the matching documenta
    # query variable is a dictionary of the search criteria
    # Removes the document matching the search criteris
    # Returns the count of deleted documents
    #
    def delete(self, query):
        # Returns 0 if query is not found or incorrectly passed
        if query is None or not isinstance(query, dict):
            return 0

        # Tries deleting any documents matching the query within the collection & returns the number of deleted documents
        try:
            result = self.collection.delete_many(query)
            return result.deleted_count
        
        # Throws error code if deletion event fails
        except PyMongoError as e:
            print(f"Delete Failed: {e}")
            return 0