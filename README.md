# CS340-Client-Server-Development

## Writing Maintainable, Readable, and Adaptable Programs

To write programs that are maintainable, readable, and adaptable, I focus on modular design, clear separation of concerns, and defensive programming practices. This approach is demonstrated best in my Project One CRUD Python module, which I reused in Project Two to connect the dashboard widgets to the MongoDB database.

The CRUD module encapsulates all database logic within a single AnimalShelter class. This allowed the dashboard code to interact with the database using clean, readable method calls without needing to know any implementation details about MongoDB connections, queries, or error handling. As a result, the dashboard code remains focused on presentation and user interaction, while the CRUD module handles all the data in the background.

Writing programs in the way that I do has a handful of advantages over some other approaches:
- Database logic exists in one place. If credentials, queries, or database structure change, updates are made within the CRUD module without ever touching the dashboard.
- Clear method names and consistent return values make the code easier to understand and debug.
- The same CRUD module could be reused in other dashboards, command-line tools, REST APIs, or future applications that need access to the animal shelter database.

The CRUD module created for these projects can be used again in the future or imporved further for multiple tasks including:
- Support additional collections or databases
- Serve as the backend for a web API
- Integrate with different front-end frameworks
- Add authentication, logging, or role-based access control


## Approaching Problems as a Computer Scientist

I approached this project by first analyzing the client requirements provided by Grazioso Salvare and then mapping those requirements to technical solutions. For example, their need to identify dogs suitable for different rescue scenarios directly influenced how database queries were structured and how dashboard filters were designed.

Rather than writing isolated scripts like I have done in previous projects, I treated the problem as a system design challenge:
1) Define the data model and access patterns
2) Build a reusable database access layer (CRUD module)
3) Design an interactive dashboard that responds dynamically to user input
4) Ensure the system works end-to-end from database to visualization

For future client requests, I would:
- Start with clear data requirements and user workflows
- Design schemas that support efficient querying
- Abstract database access into reusable modules like I accomplished with the CRUD module
- Validate inputs and handle errors consistently and early on in the process to prevent errors late in the dsahboard design steps
- Prototype queries early to ensure performance meets expectations prior to even starting visualizations

## The Role of Computer Scientists and Why It Matters

Computer scientists design, build, and maintain systems that transform raw data into meaningful, actionable insight for companies liek Grazioso Salvare. This work matters because organizations rely on accurate, efficient software to make decisions, improve workflows, and achieve their overall goals.

In a project like this, my work helps a company like Grazioso Salvare visualize their data in a more meaningful and simplistic manner, reduce their need for manual data analysis, and make faster, better informed business decisions based on the data. Projects like this show how thoughtful system design can improve efficiency, accuracy, and impact for organizations that depend on reliable technology in real world settings.
