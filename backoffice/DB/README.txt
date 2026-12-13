## hbntory db
# python create_db username password (for mysql)

# using argon2 as it is more modern, uses multiple well known methods for hashing and as ready made presets depending on hardware and security level needed
# argon2 hashes by taking input, adding a salt(random word about 16 bytes), and three settings that can be tuned: ram used, number of passes, number of threades
#parameters are stored in hash to can detect if new parameter have been set to rehash