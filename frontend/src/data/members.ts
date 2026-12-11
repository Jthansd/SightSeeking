import type { Member } from "../components/MemberCard";

export const members: Member[] = [
  {
    name: "Jonathan Wilson",
    pfp: "/team/jonathanpfp.png",
    bio: "Jonathan has a bachelor's degree in Software Engineering, and is now studying for a master's degree in Computer Science at San Diego State University. He looks forward to contributing to our team's success by engineering the frontend of the project, collaborating with the backend engineers, and deploying the site online. He hopes that Sight Seeking will allow our users to experience the great outdoors on a new level.",
    blog: [
      "Born and raised in San Diego, I've come to know the county well: its wildlife, its hidden spots, and where to find the best views. Even so, I still stumble onto new trails, overlooks, and corners worth exploring. Between the coastline, the inland valleys, the mountains, and the desert to the east, there's always something new to see, and some of my favorite moments outdoors have come from discoveries I never planned for.",
      "That sense of discovery is a big part of why we built Sight Seeking. Our hope is that people who love the outdoors can share what they've seen on a platform made specifically for them. As a local, I'm excited to share San Diego's nature with my fellow San Diegans, and as someone who travels often, I'm just as excited to have a way to find wildlife in places I don't know. Whether I'm close to home or somewhere new, I want to be able to see what's out there and what other people have already found.",
      "That's what sets Sight Seeking apart: it's built for spontaneity and discovery. You don't need to already know a spot, have an address, or plan a route ahead of time. Instead, you can open the map, see what others have spotted nearby, and add your own sightings for the next person to find. My work on the project focused on the frontend and getting the site deployed, and my goal was to make that experience feel quick and natural, so that sharing a sighting is as easy as noticing one. Every sighting someone adds makes the map a little more interesting for everyone else, and I'm excited to see it what direction it goes in.",
    ].join("\n\n"),
  },
  { 
    name: "Seth Vanegas",
    pfp: "/team/sethpfp.jpg",
    bio: "Seth is a Computer Science student at San Diego State University with interests in software development, databases, and cybersecurity. For Sight Seeking, he primarily worked on the backend by helping build the Django API, database models, wildlife reference data, and the structure that connects the website to the database.",
    blog: [
      "For me, Sight Seeking is interesting because it takes a real-world idea and turns it into a database-driven application. Spotting an animal on a hike is a simple experience, but recording it in a way that others can search, filter, and learn from takes a lot of structure behind the scenes. That challenge of turning everyday observations into organized, meaningful data is what drew me to the project.",
      "My main work on the project focused on the backend, where I helped build the Django models and API endpoints that organize and return wildlife sighting data. I also worked with data for species, regions, habitats, weather conditions, and hunting seasons so the site could support more detailed sightings. Each of those pieces adds something special to a sighting, and instead of only knowing that an animal was seen, users can see not only what it was doing, what it's habitat is like, and how it fits into the bigger picture of the region. Designing those relationships so the data stayed consistent and easy to query was one of the most rewarding parts of the project.",
      "One of the biggest things I learned from this project is how the frontend, backend, and database all need to work together. A website can look good, but the database and API are what make the information useful. Working alongside the frontend team showed me how important it is to agree on how data is shaped and passed between layers, since a small change on one side can affect everything else. This project gave us all hands-on experience with collaboration, and it's something I'll carry into future software projects.",
    ].join("\n\n"),
  },
  { 
    name: "Fadhil Al Salihi",
    pfp: "/team/fadhilpfp.jpg", 
    bio: "Fadhil holds a bachelor's degree in Software Engineering from California State University San Marcos and is currently pursuing a master's degree in Computer Science at San Diego State University. He has a strong background in software development, cloud computing, and systems engineering. He looks forward to contributing his technical skills to the SightSeeking project and helping create a platform that connects people through wildlife and nature exploration.",
    blog: [
      "SightSeeking is a database-driven web application designed to help users record, organize, and explore wildlife and nature sightings in their communities. Users can add a sighting by providing information such as the species, location, date and time, and notes, while other users can explore sightings that have been shared. The idea is to give people one place to keep track of what they observe outdoors, rather than letting those moments get lost.",
      "What makes SightSeeking unique is that it combines wildlife exploration with an organized database system, allowing users to not only share what they see but also discover what others have observed in different locations. Instead of simply posting a wildlife picture, SightSeeking connects each sighting with useful information about the species, including where and when it was spotted. Over time, those connections turn individual posts into a picture of which animals appear where, and when they are most likely to be seen.",
      "Our goal is to create a simple and useful platform that encourages people to explore nature while building a growing collection of wildlife sighting data. With my background in software development and systems engineering, I appreciate how a well-structured system can take something as personal as a walk outdoors and make it easy to share with others. Working on SightSeeking has been a great opportunity to apply those skills to a project with a real-world purpose, and I hope it helps connect people through their shared curiosity about nature.",
    ].join("\n\n"),
  },
  {
    name: "Hosna Hyat",
    bio: "Hosna Hyat is a fourth-year Computer Science student at San Diego State University with a keen interest in Information Technology and Project Management. She is passionate about applying her technical knowledge, organizational skills, and problem-solving abilities to collaborative projects. Through SightSeeking, she looks forward to expanding her experience in software development, database implementation, and team coordination while helping build a platform that encourages people to explore and appreciate wildlife and the natural world.",
    blog: [
      "SightSeeking is a project focused on making it easier for people to record, explore, and share wildlife and nature sightings. The goal is to create a platform where users can connect their observations with species and locations, helping others discover more about the natural world around them. As a Computer Science student at San Diego State University, working on SightSeeking has given me an opportunity to see how database design and software development come together to support a practical, real-world idea.",
      "One of the things I find interesting about SightSeeking is its potential to encourage people to spend more time outdoors and appreciate the wildlife around them. I have also found a new appreciation for how the project connects the technical side of computer science with something people can use to explore, connect, and learn. It is rewarding to work on something where the end result is not just working code, but a tool that could help someone notice and learn about the world around them.",
      "Through this project, I have gained a better understanding of the planning, organization, and collaboration involved in developing a software application, particularly when designing a database and connecting different parts of a system. Overall, SightSeeking has been a valuable learning experience that has helped me continue developing my technical skills while giving me a better appreciation for the teamwork and problem-solving involved in building a functional application. I look forward to seeing how the project continues to develop and how it could eventually help people connect with nature in new ways.",
    ].join("\n\n"),
  },
  {
    name: "Christena Bell",
    bio: "Christena Bell is a fourth year computer student at San Diego State with a interest in cyber security. She is helping Seth with the contribution to the backend development of the SightSeeking and just adding an additional support. She looking forward to seeing the outcome of what her and team can create while applying the learning from this course. She also looking forward to finish up this semester then doing one final run before obtaining her degree.",
    blog: [
      "Growing up, I've always loved animals and learning about wildlife. I used to spend a lot of time watching Animal Planet and learning about different animals and their habitats. Recently, I've been getting back into hiking and spending more time outdoors, so I thought SightSeeking was a really cool idea. I like that people can use the website to record animals they see while hiking and discover what other people have spotted in the same area. It's something I could actually see myself using.",
      "As a Computer Science student at San Diego State University, my main role in this project is working on the frontend of the website alongside my other teammates. I'm focused on how the website looks, how the pages are organized, and making it easy for people to use. Someone who just got back from a hike should be able to add what they saw without any confusion, and someone planning a trip should be able to quickly find what's been spotted nearby.",
      "Working on SightSeeking has helped me better understand how the frontend connects with the backend and database. Seeing the information people enter travel through the system and show up on the page has made the different parts of a web application make a lot more sense to me. I enjoy being part of this project because it combines my interest in animals and nature with what I'm learning in computer science.",
    ].join("\n\n"),
  },
  {
    name: "Vlad Jerohhin",
    bio: "Vlad is a 4th year student at SDSU majoring in Computer Science. He will work on some of the backend and help fill in a database to start. He will also review things for bugs and errors before release. He looks forward to working with the team and helping the SightSeeking project to get up and running so curious nature goers can enjoy the outdoors like never before.",
    blog: [
      "Sight Seeking is a project designed to make exploring nature and discovering wildlife easier and more enjoyable. The website allows users to share their wildlife sightings, explore what others have spotted, and discover new locations through an interactive map. Instead of relying on luck, users can see what has been spotted in an area before they ever head out.",
      "One of the things I like most about the project is how it encourages people to get outdoors and explore places they might not have known about. Whether someone enjoys hiking, photography, or just being outside, Sight Seeking gives them a simple way to connect with nature. Every sighting that gets shared becomes a chance for someone else to visit a new trail or look a little more closely at the wildlife around them.",
      "I contributed to the backend and helped come up with and implement some quality of life features to improve the user experience. Along with that, I helped fill in the database with starting data and reviewed the site for bugs and errors before release, so that the first people to use it would have a smooth experience. Overall, working on this project has been a great learning experience, and I hope it becomes a useful tool for anyone interested in the outdoors.",
    ].join("\n\n"),
  }


];