package com.claimpredictor.service;

import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.claimpredictor.dto.AuthResponse;
import com.claimpredictor.dto.LoginRequest;
import com.claimpredictor.dto.RegisterRequest;
import com.claimpredictor.entity.User;
import com.claimpredictor.exception.ConflictException;
import com.claimpredictor.exception.UnauthorizedException;
import com.claimpredictor.repository.UserRepository;

@Service
public class AuthService {

    private static final String BAD_CREDENTIALS = "Invalid email or password";

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtService jwtService;

    public AuthService(UserRepository userRepository, PasswordEncoder passwordEncoder, JwtService jwtService) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.jwtService = jwtService;
    }

    @Transactional
    public AuthResponse register(RegisterRequest request) {
        String email = normalize(request.email());
        if (userRepository.existsByEmail(email)) {
            throw new ConflictException("Email already registered");
        }
        User user = userRepository.save(new User(email, passwordEncoder.encode(request.password())));
        return new AuthResponse(jwtService.generateToken(user.getEmail()), user.getEmail());
    }

    @Transactional(readOnly = true)
    public AuthResponse login(LoginRequest request) {
        User user = userRepository.findByEmail(normalize(request.email()))
                .orElseThrow(() -> new UnauthorizedException(BAD_CREDENTIALS));
        if (!passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            throw new UnauthorizedException(BAD_CREDENTIALS);
        }
        return new AuthResponse(jwtService.generateToken(user.getEmail()), user.getEmail());
    }

    private static String normalize(String email) {
        return email.trim().toLowerCase();
    }
}