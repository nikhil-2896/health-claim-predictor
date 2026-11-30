package com.claimpredictor.service;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.UUID;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import com.claimpredictor.exception.BadRequestException;

/**
 * Stores uploaded PDFs on local disk under uploads/{userId}/{uuid}.pdf.
 * The user's filename is never used for the path, only stored as display text.
 * Swapping to S3 later only means replacing this class.
 */
@Service
public class FileStorageService {

    private static final Logger log = LoggerFactory.getLogger(FileStorageService.class);

    private final Path root;

    public FileStorageService(@Value("${app.storage.dir}") String dir) {
        this.root = Paths.get(dir).toAbsolutePath().normalize();
    }

    /** Returns the relative path of the stored file. */
    public String store(Long userId, MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new BadRequestException("File is empty");
        }
        requirePdf(file);

        String relative = userId + "/" + UUID.randomUUID() + ".pdf";
        Path target = root.resolve(relative).normalize();
        if (!target.startsWith(root)) {
            throw new BadRequestException("Invalid file path");
        }
        try {
            Files.createDirectories(target.getParent());
            try (InputStream in = file.getInputStream()) {
                Files.copy(in, target);
            }
        } catch (IOException e) {
            throw new UncheckedIOException("Could not store file", e);
        }
        return relative;
    }

    public Path resolve(String relative) {
        return root.resolve(relative).normalize();
    }

    public void delete(String relative) {
        if (relative == null) {
            return;
        }
        try {
            Files.deleteIfExists(resolve(relative));
        } catch (IOException e) {
            log.warn("Could not delete file {}: {}", relative, e.getMessage());
        }
    }

    /** Checks the real file signature, because the filename and content type come from the client. */
    private void requirePdf(MultipartFile file) {
        try (InputStream in = file.getInputStream()) {
            byte[] head = in.readNBytes(5);
            if (!"%PDF-".equals(new String(head, StandardCharsets.US_ASCII))) {
                throw new BadRequestException("Only PDF files are allowed");
            }
        } catch (IOException e) {
            throw new UncheckedIOException("Could not read file", e);
        }
    }
}