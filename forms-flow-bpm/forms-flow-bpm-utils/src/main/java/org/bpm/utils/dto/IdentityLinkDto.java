package org.bpm.utils.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import lombok.Data;

@Data
@JsonIgnoreProperties(ignoreUnknown = true)
public class IdentityLinkDto {
    /** The user ID. */
    private String userId;
    /** The group ID. */
    private String groupId;
    /** The type. */
    private String type;
}
