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
    '1. Cook the pasta according to package instructions.' || char(10) ||
    '2. Cut the chicken into bite-sized pieces.' || char(10) ||
    '3. Heat olive oil in a pan and cook the chicken until fully cooked.' || char(10) ||
    '4. Add garlic and cook briefly.' || char(10) ||
    '5. Add cream and parmesan cheese.' || char(10) ||
    '6. Season with salt and black pepper.' || char(10) ||
    '7. Mix in the cooked pasta and serve.'
);

INSERT INTO recipe_categories (recipe_id, category_id) 
VALUES (
    (SELECT id FROM recipes WHERE title = 'Creamy Chicken Pasta'), 1),
    ((SELECT id FROM recipes WHERE title = 'Creamy Chicken Pasta'), 10
);