INSERT INTO recipes (
    user_id,
    title,
    description,
    ingredients,
    instructions
) 
VALUES (
    (SELECT id FROM users WHERE username = 'Alice'),
    'Creamy Chicken Pasta',
    'A delicious and creamy chicken pasta that is easy to prepare.',
    'Chicken breast, pasta, heavy cream, garlic, parmesan cheese, olive oil, salt, black pepper',
    '1. Cook the pasta according to package instructions.
     2. Cut the chicken into bite-sized pieces.
     3. Heat olive oil in a pan and cook the chicken until fully cooked.
     4. Add garlic and cook briefly.
     5. Add cream and parmesan cheese. 
     6. Season with salt and black pepper.
     7. Mix in the cooked pasta and serve.'
);